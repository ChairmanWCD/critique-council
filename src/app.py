# Art_Critics_with_Voice_and_ImageGen.py

import os
import io
import json
import base64
import asyncio
import gradio as gr
from openai import AsyncOpenAI
from PIL import Image
from datetime import datetime
import tempfile
import re
import ssl
import certifi
import aiohttp

# Fix SSL certificate issue
ssl._create_default_https_context = ssl._create_unverified_context

# Initialize OpenAI client
client = AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))  # Set the OPENAI_API_KEY environment variable

# Define critics with their models and personas
critics = {
    "Student (4o-mini)": {
        "model": "gpt-4o-mini",
        "persona": "You are a student in the same field. You will analyze and offer feedback based off your what you learned from the artwork submitted. Then provide suggestions for improvement.",
        "voice": "alloy"  # Voice for TTS
    },
    "Professor (4o)": {
        "model": "gpt-4o",
        "persona": "You are a studio professor with decades of experience. Provide balanced critique based on concept and techniques. Provide direction and guidance based on the feedback given",
        "voice": "echo"  # Different voice for variety
    },
    "Critic (4o)": {
        "model": "gpt-4o",
        "persona": "You are an art critic. You are straightforward and to the point. Analyzing is your strong suit and you will disregard my feelings to your feedback. Provide deep contextual analysis and critique with focus on areas of improvment",
        "voice": "fable"  # Another voice option
    }
}

# Shared rubric for all critics - NOW WITH DYNAMIC CATEGORIES
SHARED_RUBRIC = """
# Identity
You are an art critique AI assistant for college-level art students.

# Output Format
Respond with a JSON object with the following structure:
{
  "strengths": [
    {"area": "<identify specific strength area based on the artwork>", "comment": "<detailed explanation of this strength>"},
    {"area": "<another strength area>", "comment": "<detailed explanation>"}
  ],
  "weaknesses": [
    {"area": "<identify specific weakness area based on the artwork>", "comment": "<detailed explanation and why it needs improvement>"},
    {"area": "<another weakness area>", "comment": "<detailed explanation>"}
  ],
  "action_items": [
    {"priority": 1, "suggestion": "<specific actionable suggestion based on the weaknesses identified>"},
    {"priority": 2, "suggestion": "<another actionable suggestion>"}
  ],
  "rating": <0-100 based on your assessment>,
  "summary": "Overall assessment in 2-3 sentences."
}

# Rules
* Analyze the artwork and identify strengths and weaknesses specific to what you observe
* The "area" fields should be dynamically determined based on the actual artwork (e.g., if it's abstract art, you might focus on "Color Harmony", "Gestural Movement", "Emotional Impact" etc. If it's a portrait, you might focus on "Facial Proportions", "Lighting", "Expression" etc.)
* Do NOT use generic categories - be specific to what you see in this particular piece
* Identify at least 2 strengths and 2 areas for improvement based on your analysis
* Provide 2-3 specific, actionable suggestions that directly address the weaknesses you identified
* Rate the work on a scale of 0-100 based on your assessment
* Keep tone constructive and educational
* Reference relevant art principles, techniques, or artists when appropriate to the specific style/medium you observe
"""

# Cache to avoid duplicate API calls
critique_cache = {}
audio_cache = {}
image_cache = {}

async def generate_image_from_suggestion(suggestion_text, original_prompt="", critique_context="", progress_callback=None):
    """Generate an image based on the suggestion using DALL-E 3"""
    print(f"\n=== Starting image generation ===")
    print(f"Suggestion: {suggestion_text}")
    print(f"Original prompt: {original_prompt}")
    print(f"Critique context length: {len(critique_context) if critique_context else 0}")
    
    try:
        # Create a cache key
        cache_key = hash(suggestion_text + original_prompt + critique_context)
        
        # Check if we have this image cached
        if cache_key in image_cache:
            print("Returning cached image")
            if progress_callback:
                progress_callback(1.0, desc="Using cached image")
            return image_cache[cache_key]
        
        if progress_callback:
            progress_callback(0.2, desc="Preparing prompt...")
        
        # Extract key information from the critique context
        artwork_description = ""
        if critique_context:
            # Try to extract artwork description from the critique
            lines = critique_context.split('\n')
            for i, line in enumerate(lines):
                if "summary" in line.lower() and i + 1 < len(lines):
                    artwork_description = lines[i + 1][:200]  # Get summary line
                    break
        
        # Create a more contextual prompt
        image_prompt = f"Create an educational art tutorial image that shows how to implement this specific improvement: {suggestion_text}"
        
        if original_prompt:
            image_prompt += f"\n\nOriginal artwork context: {original_prompt}"
        
        if artwork_description:
            image_prompt += f"\n\nCurrent artwork description: {artwork_description}"
        
        # Add instruction to make it educational
        image_prompt += "\n\nShow a clear before/after comparison or step-by-step visual guide. Make it educational and specific to the suggestion."
        
        # Limit prompt length
        image_prompt = image_prompt[:1000]
        print(f"Final image prompt: {image_prompt}")
        
        if progress_callback:
            progress_callback(0.4, desc="Calling DALL-E 3...")
        
        print("Calling OpenAI DALL-E 3 API...")
        # Call DALL-E 3 API
        response = await client.images.generate(
            model="dall-e-3",
            prompt=image_prompt,
            size="1024x1024",
            quality="standard",
            n=1,
        )
        
        # Get the image URL
        image_url = response.data[0].url
        print(f"Got image URL: {image_url[:100]}...")
        
        if progress_callback:
            progress_callback(0.7, desc="Downloading image...")
        
        # Download the image with SSL context fix
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        print("Downloading image...")
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        async with aiohttp.ClientSession(connector=connector) as session:
            async with session.get(image_url) as resp:
                image_data = await resp.read()
        
        print(f"Downloaded {len(image_data)} bytes")
        
        if progress_callback:
            progress_callback(0.9, desc="Saving image...")
        
        # Get Downloads folder path
        downloads_path = os.path.expanduser("~/Downloads")
        if not os.path.exists(downloads_path):
            os.makedirs(downloads_path)
        
        # Create a unique filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        # Clean the suggestion text for filename
        clean_suggestion = re.sub(r'[^\w\s-]', '', suggestion_text)[:50]
        clean_suggestion = re.sub(r'[-\s]+', '-', clean_suggestion)
        
        filename = f"art_suggestion_{clean_suggestion}_{timestamp}.png"
        image_path = os.path.join(downloads_path, filename)
        
        # Save the image
        with open(image_path, 'wb') as f:
            f.write(image_data)
        
        print(f"Saved image to: {image_path}")
        
        # Also save to PIL Image for display in Gradio
        from PIL import Image as PILImage
        import io as iolib
        pil_image = PILImage.open(iolib.BytesIO(image_data))
        
        # Cache the path and PIL image
        image_cache[cache_key] = (image_path, pil_image)
        
        if progress_callback:
            progress_callback(1.0, desc="Image ready!")
        
        return (image_path, pil_image)
        
    except Exception as e:
        print(f"Image Generation Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return (None, None)

async def extract_suggestions_from_critique(critique_text):
    """Extract actionable suggestions from critique text"""
    suggestions = []
    full_critique_data = None
    
    print(f"Extracting suggestions from critique text of length: {len(critique_text)}")
    
    try:
        # Try to parse JSON first
        if "```" in critique_text:
            json_match = re.search(r'```(?:json)?\s*({.*?})\s*```', critique_text, re.DOTALL)
            if json_match:
                critique_text_json = json_match.group(1)
            else:
                critique_text_json = critique_text
        else:
            critique_text_json = critique_text
        
        data = json.loads(critique_text_json)
        full_critique_data = data
        print(f"Successfully parsed JSON data")
        
        if "action_items" in data:
            for item in data["action_items"]:
                if isinstance(item, dict) and "suggestion" in item:
                    # Include context about what weakness this addresses
                    suggestion_with_context = item["suggestion"]
                    
                    # Try to find related weakness
                    if "weaknesses" in data:
                        for weakness in data["weaknesses"]:
                            if isinstance(weakness, dict) and "area" in weakness:
                                # Check if this suggestion might relate to this weakness
                                if any(word in item["suggestion"].lower() for word in weakness["area"].lower().split()):
                                    suggestion_with_context = f"{item['suggestion']} (Related to {weakness['area']})"
                                    break
                    
                    suggestions.append(suggestion_with_context)
                    print(f"Found suggestion: {suggestion_with_context[:50]}...")
                elif isinstance(item, str):
                    suggestions.append(item)
                    print(f"Found suggestion: {item[:50]}...")
    except Exception as e:
        print(f"JSON parsing failed: {e}, trying regex approach")
        # Fallback: extract suggestions using regex
        lines = critique_text.split('\n')
        in_action_section = False
        
        for line in lines:
            if "action items" in line.lower() or "suggestions" in line.lower():
                in_action_section = True
                continue
            
            if in_action_section and line.strip():
                # Look for bullet points or numbered items
                if re.match(r'^[\s\-\*\•\d\.]+\s*(.+)', line):
                    suggestion = re.sub(r'^[\s\-\*\•\d\.]+\s*', '', line).strip()
                    if suggestion and len(suggestion) > 10:
                        suggestions.append(suggestion)
                        print(f"Found suggestion via regex: {suggestion[:50]}...")
    
    print(f"Total suggestions found: {len(suggestions)}")
    return suggestions[:3]  # Return top 3 suggestions

async def text_to_speech(text, voice="alloy", progress_callback=None):
    """Convert text to speech using OpenAI TTS API"""
    try:
        # Create a cache key
        cache_key = (hash(text), voice)
        
        # Check if we have this audio cached
        if cache_key in audio_cache:
            if progress_callback:
                progress_callback(1.0, desc="Using cached audio")
            return audio_cache[cache_key]
        
        if progress_callback:
            progress_callback(0.5, desc="Calling OpenAI TTS API...")
        
        # Call OpenAI TTS API
        response = await client.audio.speech.create(
            model="tts-1",  # or "tts-1-hd" for higher quality
            voice=voice,
            input=text[:4096]  # Limit text length to API maximum
        )
        
        if progress_callback:
            progress_callback(0.8, desc="Saving audio file...")
        
        # Save audio to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
            tmp_file.write(response.content)
            audio_path = tmp_file.name
        
        # Cache the file path
        audio_cache[cache_key] = audio_path
        
        if progress_callback:
            progress_callback(1.0, desc="Audio ready!")
        
        return audio_path
        
    except Exception as e:
        print(f"TTS Error: {str(e)}")
        return None

async def call_one_critic(img_bytes, prompt, critic_name, critic_config):
    """Call a single critic model and stream the response"""
    
    # Create a cache key from image hash, prompt, and critic
    cache_key = (hash(img_bytes), prompt, critic_name)
    
    # Check if we have this critique cached
    if cache_key in critique_cache:
        # For streaming simulation from cache
        cached_result = critique_cache[cache_key]
        for i in range(0, len(cached_result), 10):
            yield cached_result[i:i+10]
            await asyncio.sleep(0.01)
        return

    # Convert image to base64 data-URI for OpenAI vision models
    b64 = base64.b64encode(img_bytes).decode()
    image_url = f"data:image/jpeg;base64,{b64}"
    
    try:
        # Call OpenAI API with streaming
        stream = await client.chat.completions.create(
            model=critic_config["model"],
            stream=True,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SHARED_RUBRIC + critic_config["persona"]},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": image_url}},
                    {"type": "text", "text": prompt or "Please critique this artwork."}
                ]}
            ]
        )
        
        # Collect the full response for caching
        full_response = ""
        
        # Stream the response chunks
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_response += content
                yield content
        
        # Cache the result for future use
        critique_cache[cache_key] = full_response
        
    except Exception as e:
        error_msg = f"Error: {str(e)}"
        yield error_msg

async def format_critique(json_text):
    """Format the JSON critique into readable text"""
    try:
        # Try to parse the JSON
        data = json.loads(json_text)
        
        formatted = "# Critique Summary\n\n"
        
        # Add summary if available
        if "summary" in data:
            formatted += f"{data['summary']}\n\n"
        
        # Add rating if available
        if "rating" in data:
            formatted += f"**Rating:** {data['rating']}/100\n\n"
        
        # Add strengths
        if "strengths" in data and data["strengths"]:
            formatted += "## Strengths\n"
            for item in data["strengths"]:
                if isinstance(item, dict) and "area" in item and "comment" in item:
                    formatted += f"- **{item['area']}**: {item['comment']}\n"
                else:
                    formatted += f"- {item}\n"
            formatted += "\n"
        
        # Add weaknesses
        if "weaknesses" in data and data["weaknesses"]:
            formatted += "## Areas for Improvement\n"
            for item in data["weaknesses"]:
                if isinstance(item, dict) and "area" in item and "comment" in item:
                    formatted += f"- **{item['area']}**: {item['comment']}\n"
                else:
                    formatted += f"- {item}\n"
            formatted += "\n"
        
        # Add action items
        if "action_items" in data and data["action_items"]:
            formatted += "## Action Items\n"
            # Sort by priority if available
            sorted_items = sorted(data["action_items"], 
                                 key=lambda x: x.get("priority", 999) if isinstance(x, dict) else 999)
            for item in sorted_items:
                if isinstance(item, dict) and "suggestion" in item:
                    priority = f"(Priority: {item['priority']})" if "priority" in item else ""
                    formatted += f"- {item['suggestion']} {priority}\n"
                else:
                    formatted += f"- {item}\n"
        
        return formatted
    
    except json.JSONDecodeError:
        # If JSON parsing fails, return the raw text
        return "```\n" + json_text + "\n```\n\n(Note: Could not parse JSON format)"
    except Exception as e:
        return f"Error formatting critique: {str(e)}\n\nRaw response:\n{json_text}"

async def get_critiques(image, prompt, critic_names, progress=gr.Progress()):
    """Get critiques from selected critics"""
    if image is None:
        return ["Please upload an image"] * len(critics)
    
    progress(0, desc="Preparing image for analysis...")
    
    # Convert image to bytes
    img_bytes = io.BytesIO()
    image.save(img_bytes, format="JPEG")
    img_data = img_bytes.getvalue()
    
    progress(0.1, desc="Starting critique generation...")
    
    # Process each critic in parallel
    async def process_critic(name, idx):
        if name in critic_names:
            progress((idx + 0.5) / len(critic_names), 
                    desc=f"Getting critique from {name}...")
            json_text = ""
            async for chunk in call_one_critic(img_data, prompt, name, critics[name]):
                json_text += chunk
            try:
                result = await format_critique(json_text)
                progress((idx + 1) / len(critic_names), 
                        desc=f"Completed {name}")
                return result
            except:
                return json_text
        else:
            return ""
    
    # Run all critic processes concurrently
    tasks = [process_critic(name, i) for i, name in enumerate(critics.keys())]
    results = await asyncio.gather(*tasks)
    
    progress(1.0, desc="All critiques complete!")
    
    return results

# Function to generate audio for a specific critic
async def generate_audio(critique_text, critic_name, progress_callback=None):
    """Generate audio for a specific critic's critique"""
    if not critique_text or critique_text == "Please upload an image" or critique_text == "":
        return None
    
    # Get the voice for this critic
    voice = critics[critic_name]["voice"]
    
    # Strip markdown formatting for cleaner audio
    # Remove markdown headers
    clean_text = re.sub(r'#{1,6}\s+', '', critique_text)
    # Remove bold/italic markers
    clean_text = re.sub(r'\*{1,2}([^\*]+)\*{1,2}', r'\1', clean_text)
    # Remove bullet points
    clean_text = re.sub(r'^\s*[-\*]\s+', '', clean_text, flags=re.MULTILINE)
    
    # Convert text to speech
    audio_path = await text_to_speech(clean_text, voice, progress_callback)
    
    return audio_path

# Wrapper functions for each critic's audio generation
async def generate_audio_critic1(critique):
    critic_names = list(critics.keys())
    return await generate_audio(critique, critic_names[0])

async def generate_audio_critic2(critique):
    critic_names = list(critics.keys())
    return await generate_audio(critique, critic_names[1])

async def generate_audio_critic3(critique):
    critic_names = list(critics.keys())
    return await generate_audio(critique, critic_names[2])

# Function to generate images from suggestions
async def generate_suggestion_images(critique_text, original_prompt):
    """Generate images based on suggestions in the critique"""
    if not critique_text or critique_text == "Please upload an image":
        return None, None, None
    
    # Extract suggestions from critique
    suggestions = await extract_suggestions_from_critique(critique_text)
    
    if not suggestions:
        return None, None, None
    
    # Generate images for up to 3 suggestions
    images = []
    for i, suggestion in enumerate(suggestions[:3]):
        # Pass the full critique text as context
        result = await generate_image_from_suggestion(
            suggestion, 
            original_prompt, 
            critique_context=critique_text
        )
        if isinstance(result, tuple):
            path, pil_image = result
            images.append(pil_image)  # Use PIL image for display
        else:
            images.append(None)
    
    # Pad with None if less than 3 suggestions
    while len(images) < 3:
        images.append(None)
    
    return images[0], images[1], images[2]

# FIXED: Updated to accept individual critique parameters
def save_critique(image, *critiques):
    """Save the critiques to a file"""
    if image is None or not any(critiques):
        return "Nothing to save"
    
    # Get Downloads folder path
    downloads_path = os.path.expanduser("~/Downloads")
    if not os.path.exists(downloads_path):
        os.makedirs(downloads_path)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"art_critique_{timestamp}.txt"
    filepath = os.path.join(downloads_path, filename)
    
    with open(filepath, "w") as f:
        f.write("ART CRITIQUE REPORT\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        for i, (name, critique) in enumerate(zip(critics.keys(), critiques)):
            if critique:
                f.write(f"=== {name} ===\n\n")
                f.write(critique)
                f.write("\n\n")
    
    return f"Saved to {filepath}"

# Create the Gradio interface
with gr.Blocks(title="College Art Critique") as demo:
    gr.Markdown("""
    # College Art Critique
    
    Upload your artwork, add a prompt or question about your work, and select which AI critics you'd like feedback from.
    
    **Example prompts:**
    - "Critique my use of color and composition in this landscape painting."
    - "How can I improve the perspective in this architectural drawing?"
    - "Analyze the emotional impact of this portrait."
    """)
    
    with gr.Row():
        with gr.Column(scale=1):
            img_input = gr.Image(label="Upload Artwork", type="pil")
            txt_prompt = gr.Textbox(
                label="Prompt / Question (optional)", 
                placeholder="What would you like feedback on?",
                lines=3
            )
            chk_critics = gr.CheckboxGroup(
                choices=list(critics.keys()),
                value=[list(critics.keys())[0]],  # Default to first critic
                label="Select Critics"
            )
            btn_submit = gr.Button("Get Critiques", variant="primary")
            btn_save = gr.Button("Save Critiques to File")
            save_output = gr.Textbox(label="Save Status")
    
    # Create output boxes and audio players for each critic
    out_boxes = []
    audio_players = []
    audio_buttons = []
    image_buttons = []
    
    with gr.Column(scale=2):
        for i, name in enumerate(critics.keys()):
            with gr.Group():
                gr.Markdown(f"### {name}")
                out_box = gr.Textbox(label=f"Critique", elem_id=f"critic-{i}", lines=10)
                with gr.Row():
                    audio_btn = gr.Button(f"🔊 Generate Audio", size="sm", elem_id=f"audio-btn-{i}")
                    image_btn = gr.Button(f"🎨 Generate Visual Examples", size="sm", elem_id=f"image-btn-{i}")
                    audio_player = gr.Audio(label="Audio Critique", visible=False, elem_id=f"audio-{i}")
                
                out_boxes.append(out_box)
                audio_buttons.append(audio_btn)
                audio_players.append(audio_player)
                image_buttons.append(image_btn)
    
    # Add section for generated images
    with gr.Row():
        gr.Markdown("## Generated Visual Examples")
    
    with gr.Row():
        generated_images = [
            gr.Image(label="Suggestion 1", visible=False),
            gr.Image(label="Suggestion 2", visible=False),
            gr.Image(label="Suggestion 3", visible=False)
        ]
    
    # Set up the event handlers
    btn_submit.click(
        fn=get_critiques,
        inputs=[img_input, txt_prompt, chk_critics],
        outputs=out_boxes,
        concurrency_limit=3,
        show_progress=True
    )
    
    # Set up audio generation for each critic
    audio_functions = [generate_audio_critic1, generate_audio_critic2, generate_audio_critic3]
    
    for i, (btn, out_box, audio_player, audio_fn) in enumerate(zip(audio_buttons, out_boxes, audio_players, audio_functions)):
        def make_audio_handler(audio_func, player):
            async def handler(critique_text, progress=gr.Progress()):
                if critique_text and critique_text.strip():
                    progress(0, desc="Preparing audio generation...")
                    progress(0.3, desc="Converting text to speech...")
                    
                    # Create progress callback
                    def progress_cb(val, desc):
                        progress(val, desc=desc)
                    
                    audio_path = await audio_func(critique_text)
                    progress(0.9, desc="Finalizing audio...")
                    if audio_path:
                        progress(1.0, desc="Audio ready!")
                        return gr.update(visible=True, value=audio_path)
                    else:
                        return gr.update(visible=True, value=None)
                return gr.update(visible=False)
            return handler
        
        btn.click(
            fn=make_audio_handler(audio_fn, audio_player),
            inputs=out_box,
            outputs=audio_player,
            show_progress=True
        )
    
    # Set up image generation for each critic - FIXED VERSION
    for i, (btn, out_box) in enumerate(zip(image_buttons, out_boxes)):
        def make_image_handler(index):
            def handler(critique_text, prompt):
                print(f"\n=== Image Generation Handler Called for Critic {index} ===")
                print(f"Critique text length: {len(critique_text) if critique_text else 0}")
                print(f"Prompt: {prompt}")
                
                if not critique_text or critique_text == "Please upload an image":
                    print("No critique text available")
                    return [gr.update(visible=False)] * 3
                
                # Run the async function synchronously
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    img1, img2, img3 = loop.run_until_complete(
                        generate_suggestion_images(critique_text, prompt)
                    )
                    print(f"Generated images: {[img1, img2, img3]}")
                    return [
                        gr.update(visible=True, value=img1) if img1 else gr.update(visible=False),
                        gr.update(visible=True, value=img2) if img2 else gr.update(visible=False),
                        gr.update(visible=True, value=img3) if img3 else gr.update(visible=False)
                    ]
                except Exception as e:
                    print(f"Error in image handler: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    return [gr.update(visible=False)] * 3
                finally:
                    loop.close()
            return handler
        
        btn.click(
            fn=make_image_handler(i),
            inputs=[out_box, txt_prompt],
            outputs=generated_images
        )
    
    # FIXED: Changed to concatenate img_input with out_boxes
    btn_save.click(
        fn=save_critique,
        inputs=[img_input] + out_boxes,
        outputs=save_output
    )
    
    # Add examples
    gr.Examples(
        examples=[
            ["examples/landscape.jpg", "How can I improve the composition of this landscape?"],
            ["examples/portrait.jpg", "Critique my use of light and shadow in this portrait."],
            ["examples/abstract.jpg", "What emotions does this abstract piece convey?"]
        ],
        inputs=[img_input, txt_prompt]
    )

# Launch the app
if __name__ == "__main__":
    demo.queue().launch(share=True)
