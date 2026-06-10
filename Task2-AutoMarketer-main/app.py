import os
import sys
import json

# Handle Windows terminal emoji encoding issues gracefully
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(errors="replace")
        sys.stderr.reconfigure(errors="replace")
    except AttributeError:
        pass

from flask import Flask, request, jsonify, render_template, send_from_directory, Response
from main import run_pipeline

app = Flask(__name__, template_folder="templates", static_folder="output")

# Ensure output directory exists
os.makedirs("output", exist_ok=True)
os.makedirs("templates", exist_ok=True)

@app.route("/")
def index():
    """Render the dashboard UI."""
    return render_template("index.html")

@app.route("/api/generate", methods=["POST"])
def generate():
    """
    Fallback blocking endpoint to trigger the marketing pipeline for a given URL.
    Expects JSON: { "url": "https://example.com", "platform": "linkedin", "objective": "launch", "template": "glass" }
    """
    data = request.json or {}
    url = data.get("url", "").strip()
    platform = data.get("platform", "general").strip()
    objective = data.get("objective", "general").strip()
    template = data.get("template", "glass").strip()
    
    if not url:
        return jsonify({"success": False, "error": "URL is required"}), 400
        
    try:
        # Run the orchestrator pipeline
        campaign_dir, metadata = run_pipeline(url, "output", platform=platform, objective=objective, visual_template=template)
        if not campaign_dir:
            return jsonify({"success": False, "error": "Pipeline execution failed"}), 500
            
        campaign_id = os.path.basename(campaign_dir)
        metadata["campaign_id"] = campaign_id
        
        return jsonify({
            "success": True,
            "campaign_id": campaign_id,
            "metadata": metadata
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/generate/stream", methods=["GET"])
def generate_stream():
    """
    Real-time SSE progress stream for marketing pipeline execution.
    Expects URL arguments: url, platform, objective, template
    """
    url = request.args.get("url", "").strip()
    platform = request.args.get("platform", "general").strip()
    objective = request.args.get("objective", "general").strip()
    template = request.args.get("template", "glass").strip()
    
    if not url:
        return jsonify({"success": False, "error": "URL parameter is required"}), 400
        
    def event_generator():
        import queue
        import threading
        
        event_queue = queue.Queue()
        
        def pipeline_worker():
            try:
                def status_cb(step, status, message, data=None):
                    event_queue.put({
                        "type": "event",
                        "step": step,
                        "status": status,
                        "message": message,
                        "data": data
                    })
                
                campaign_dir, metadata = run_pipeline(
                    url=url,
                    output_root="output",
                    platform=platform,
                    objective=objective,
                    visual_template=template,
                    status_callback=status_cb
                )
                
                if campaign_dir:
                    campaign_id = os.path.basename(campaign_dir)
                    metadata["campaign_id"] = campaign_id
                    event_queue.put({
                        "type": "done",
                        "campaign_id": campaign_id,
                        "metadata": metadata
                    })
                else:
                    event_queue.put({
                        "type": "error",
                        "error": "Pipeline execution completed with empty folder output."
                    })
            except Exception as e:
                event_queue.put({
                    "type": "error",
                    "error": str(e)
                })
                
        # Start worker thread
        t = threading.Thread(target=pipeline_worker)
        t.daemon = True
        t.start()
        
        # Stream events to EventSource
        while True:
            try:
                item = event_queue.get(timeout=60) # Fail if thread hangs for 60s
                if item["type"] == "done":
                    yield f"data: {json.dumps({'step': 'done', 'status': 'success', 'campaign_id': item['campaign_id'], 'metadata': item['metadata']})}\n\n"
                    break
                elif item["type"] == "error":
                    yield f"data: {json.dumps({'step': 'error', 'status': 'error', 'message': item['error']})}\n\n"
                    break
                else:
                    yield f"data: {json.dumps({'step': item['step'], 'status': item['status'], 'message': item['message'], 'data': item['data']})}\n\n"
            except queue.Empty:
                yield f"data: {json.dumps({'step': 'heartbeat', 'status': 'info', 'message': 'Pipeline is processing...'})}\n\n"
                
    return Response(event_generator(), mimetype="text/event-stream")

@app.route("/api/refine_caption", methods=["POST"])
def refine_caption():
    """
    Refine copy using user prompt guidance and regenerate fallback visual image automatically.
    Expects JSON: { "campaign_id": "campaign_folder", "instruction": "Make it shorter" }
    """
    data = request.json or {}
    campaign_id = data.get("campaign_id", "").strip()
    instruction = data.get("instruction", "").strip()
    
    if not campaign_id or not instruction:
        return jsonify({"success": False, "error": "Campaign ID and instruction are required"}), 400
        
    campaign_dir = os.path.join("output", campaign_id)
    if not os.path.exists(campaign_dir) or not os.path.isdir(campaign_dir):
        return jsonify({"success": False, "error": "Campaign folder not found"}), 404
        
    metadata_path = os.path.join(campaign_dir, "metadata.json")
    if not os.path.exists(metadata_path):
        return jsonify({"success": False, "error": "Campaign metadata not found"}), 404
        
    try:
        # Load existing metadata
        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)
            
        from llm import refine_caption_with_llm
        refined_data = refine_caption_with_llm(metadata, instruction)
        
        # Save updated texts
        metadata["caption"] = refined_data["caption"]
        metadata["tone"] = refined_data["tone"]
        
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4)
            
        # Write updated text file
        caption_path = os.path.join(campaign_dir, "caption.txt")
        with open(caption_path, "w", encoding="utf-8") as f:
            f.write(refined_data["caption"])
            
        # Update latest soft-cache if this matches
        latest_dir = os.path.join("output", "latest")
        latest_meta_path = os.path.join(latest_dir, "metadata.json")
        if os.path.exists(latest_meta_path):
            try:
                with open(latest_meta_path, "r", encoding="utf-8") as f:
                    latest_meta = json.load(f)
                if latest_meta.get("timestamp") == metadata.get("timestamp"):
                    with open(latest_meta_path, "w", encoding="utf-8") as f:
                        json.dump(metadata, f, indent=4)
                    with open(os.path.join(latest_dir, "caption.txt"), "w", encoding="utf-8") as f:
                        f.write(refined_data["caption"])
            except Exception as e:
                print(f"[Warning] Failed to update latest cache: {e}")
                
        # Regenerate fallback Pillow visual dynamically with new caption!
        from image_generator import generate_image
        image_path = os.path.join(campaign_dir, "marketing_image.png")
        
        theme_colors = metadata.get("theme_colors", {"primary": "#8338ec", "secondary": "#00f5d4"})
        visual_template = metadata.get("visual_template", "glass")
        
        generated_image = generate_image(
            prompt=metadata.get("image_prompt", ""),
            caption=refined_data["caption"],
            title=metadata.get("title", "Marketing Campaign"),
            output_path=image_path,
            primary_color=theme_colors.get("primary"),
            secondary_color=theme_colors.get("secondary"),
            visual_template=visual_template
        )
        
        if generated_image:
            metadata["status"] = "Success"
            if os.path.exists(latest_meta_path):
                if latest_meta.get("timestamp") == metadata.get("timestamp"):
                    import shutil
                    shutil.copy2(image_path, os.path.join(latest_dir, "marketing_image.png"))
                    
            # Save final metadata status
            with open(metadata_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=4)
                
        metadata["campaign_id"] = campaign_id
        return jsonify({
            "success": True,
            "message": "Campaign copywriting refined successfully!",
            "metadata": metadata
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/regenerate_image", methods=["POST"])
def regenerate_image_route():
    """
    Regenerate the campaign visual graphic using an updated custom prompt.
    Expects JSON: { "campaign_id": "campaign_id", "prompt": "updated image prompt" }
    """
    data = request.json or {}
    campaign_id = data.get("campaign_id", "").strip()
    prompt = data.get("prompt", "").strip()
    
    if not campaign_id or not prompt:
        return jsonify({"success": False, "error": "Campaign ID and prompt are required"}), 400
        
    campaign_dir = os.path.join("output", campaign_id)
    if not os.path.exists(campaign_dir) or not os.path.isdir(campaign_dir):
        return jsonify({"success": False, "error": "Campaign folder not found"}), 404
        
    metadata_path = os.path.join(campaign_dir, "metadata.json")
    if not os.path.exists(metadata_path):
        return jsonify({"success": False, "error": "Campaign metadata not found"}), 404
        
    try:
        # Load existing metadata
        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)
            
        # Paths
        prompt_path = os.path.join(campaign_dir, "image_prompt.txt")
        image_path = os.path.join(campaign_dir, "marketing_image.png")
        
        # Overwrite prompt file
        with open(prompt_path, "w", encoding="utf-8") as f:
            f.write(prompt)
            
        # Get theme parameters from metadata
        title = metadata.get("title", "Marketing Campaign")
        caption = metadata.get("caption", "")
        theme_colors = metadata.get("theme_colors", {"primary": "#8338ec", "secondary": "#00f5d4"})
        visual_template = metadata.get("visual_template", "glass")
        
        from image_generator import generate_image
        
        # Run generation
        generated_image = generate_image(
            prompt=prompt,
            caption=caption,
            title=title,
            output_path=image_path,
            primary_color=theme_colors.get("primary"),
            secondary_color=theme_colors.get("secondary"),
            visual_template=visual_template
        )
        
        # Update metadata
        metadata["image_prompt"] = prompt
        metadata["status"] = "Success" if generated_image else "Success_With_Failed_Image"
        
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4)
            
        # Update latest soft-cache if this matches
        latest_dir = os.path.join("output", "latest")
        latest_meta_path = os.path.join(latest_dir, "metadata.json")
        if os.path.exists(latest_meta_path):
            try:
                with open(latest_meta_path, "r", encoding="utf-8") as f:
                    latest_meta = json.load(f)
                if latest_meta.get("timestamp") == metadata.get("timestamp"):
                    with open(latest_meta_path, "w", encoding="utf-8") as f:
                        json.dump(metadata, f, indent=4)
                    with open(os.path.join(latest_dir, "image_prompt.txt"), "w", encoding="utf-8") as f:
                        f.write(prompt)
                    if generated_image and os.path.exists(image_path):
                        import shutil
                        shutil.copy2(image_path, os.path.join(latest_dir, "marketing_image.png"))
            except Exception as e:
                print(f"[Warning] Failed to update latest cache: {e}")
                
        return jsonify({
            "success": True,
            "message": "Visual graphic regenerated successfully!",
            "metadata": metadata
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/campaigns", methods=["GET"])
def list_campaigns():
    """
    Scan the output directory and return metadata of all previous campaigns.
    Ordered by newest timestamp first.
    """
    campaigns = []
    output_dir = "output"
    
    if not os.path.exists(output_dir):
        return jsonify([])
        
    # List all subdirectories
    for folder in os.listdir(output_dir):
        # Ignore system folders and the 'latest' folder
        if folder == "latest" or not folder.startswith("campaign_"):
            continue
            
        folder_path = os.path.join(output_dir, folder)
        if os.path.isdir(folder_path):
            metadata_path = os.path.join(folder_path, "metadata.json")
            if os.path.exists(metadata_path):
                try:
                    with open(metadata_path, "r", encoding="utf-8") as f:
                        meta = json.load(f)
                    meta["campaign_id"] = folder
                    campaigns.append(meta)
                except Exception as e:
                    print(f"[Warning] Failed to read metadata in {folder}: {e}")
                    
    # Sort campaigns by timestamp (newest first)
    campaigns.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return jsonify(campaigns)

@app.route("/api/campaigns/<campaign_id>", methods=["DELETE"])
def delete_campaign(campaign_id):
    """
    Delete campaign files and directory.
    """
    campaign_dir = os.path.join("output", campaign_id)
    if not os.path.exists(campaign_dir) or not os.path.isdir(campaign_dir):
        return jsonify({"success": False, "error": "Campaign folder not found"}), 404
        
    try:
        import shutil
        shutil.rmtree(campaign_dir)
        return jsonify({"success": True, "message": f"Campaign {campaign_id} deleted successfully."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/campaigns/<campaign_id>/image")
def get_image(campaign_id):
    """Serve the marketing image of a specific campaign."""
    directory = os.path.join("output", campaign_id)
    if os.path.exists(os.path.join(directory, "marketing_image.png")):
        return send_from_directory(directory, "marketing_image.png")
    return "Image not found", 404

@app.route("/api/campaigns/<campaign_id>/files/<filename>")
def get_file(campaign_id, filename):
    """Serve other campaign files (caption, prompt, scraped text)."""
    directory = os.path.join("output", campaign_id)
    if filename in ["caption.txt", "image_prompt.txt", "scraped_content.txt", "metadata.json"]:
        return send_from_directory(directory, filename)
    return "File not found", 404

if __name__ == "__main__":
    # Start local development server
    port = int(os.environ.get("PORT", 5000))
    print(f"\n==========================================")
    print(f"*** AUTO-MARKETER APP LAUNCHED AT: http://localhost:{port} ***")
    print(f"==========================================\n")
    app.run(host="127.0.0.1", port=port, debug=True)
