#!/usr/bin/env python3
"""
Venice.ai API Test Script
Tests chat completions, web search, and image generation capabilities
"""

import os
import json
import base64
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Venice client (OpenAI-compatible)
client = OpenAI(
    api_key=os.getenv("VENICE_API_KEY"),
    base_url="https://api.venice.ai/api/v1"
)


def test_chat_completion():
    """Test basic chat completion"""
    print("\n=== Testing Chat Completion ===")
    
    response = client.chat.completions.create(
        model="llama-3.3-70b",
        messages=[
            {"role": "user", "content": "What is Venice.ai in one sentence?"}
        ],
        max_tokens=100
    )
    
    print(f"Response: {response.choices[0].message.content}")
    print(f"Model: {response.model}")
    return response


def test_web_search_chat():
    """Test chat with web search enabled"""
    print("\n=== Testing Chat with Web Search ===")
    
    # Use model feature suffix to enable web search
    response = client.chat.completions.create(
        model="llama-3.3-70b:enable_web_search=on&enable_web_citations=true",
        messages=[
            {"role": "user", "content": "What are the latest developments in AI this week?"}
        ],
        max_tokens=300
    )
    
    print(f"Response: {response.choices[0].message.content}")
    return response


def test_image_generation():
    """Test image generation"""
    print("\n=== Testing Image Generation ===")
    
    # Note: Using raw HTTP request since OpenAI SDK doesn't support Venice's image endpoint
    import requests
    
    url = "https://api.venice.ai/api/v1/image/generate"
    headers = {
        "Authorization": f"Bearer {os.getenv('VENICE_API_KEY')}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "flux-2-max",
        "prompt": "A serene mountain landscape at sunset with vibrant colors",
        "negative_prompt": "blurry, low quality",
        "width": 1024,
        "height": 1024,
        "steps": 20,
        "cfg_scale": 7.5,
        "variants": 1,
        "format": "png",
        "return_binary": False,
        "enable_web_search": False
    }
    
    response = requests.post(url, headers=headers, json=payload)
    
    if response.status_code == 200:
        result = response.json()
        print(f"Image generated successfully!")
        print(f"Number of images: {len(result.get('images', []))}")
        
        # Save the first image
        if result.get('images'):
            image_data = result['images'][0]
            
            # If base64 encoded
            if isinstance(image_data, str) and image_data.startswith('data:image'):
                # Extract base64 data
                base64_data = image_data.split(',')[1]
                image_bytes = base64.b64decode(base64_data)
            elif isinstance(image_data, str):
                image_bytes = base64.b64decode(image_data)
            else:
                image_bytes = image_data
            
            with open('venice_generated_image.png', 'wb') as f:
                f.write(image_bytes)
            print("Image saved as: venice_generated_image.png")
        
        return result
    else:
        print(f"Error: {response.status_code}")
        print(f"Response: {response.text}")
        return None


def test_streaming_chat():
    """Test streaming chat completion"""
    print("\n=== Testing Streaming Chat ===")
    
    stream = client.chat.completions.create(
        model="llama-3.3-70b",
        messages=[
            {"role": "user", "content": "Count from 1 to 5 slowly"}
        ],
        stream=True,
        max_tokens=50
    )
    
    print("Streaming response: ", end="", flush=True)
    for chunk in stream:
        if chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
    print()


def main():
    """Run all tests"""
    print("Venice.ai API Test Suite")
    print("=" * 50)
    
    # Check if API key is set
    if not os.getenv("VENICE_API_KEY"):
        print("Error: VENICE_API_KEY not found in environment variables")
        print("Please set it in your .env file")
        return
    
    try:
        # Run tests
        test_chat_completion()
        test_streaming_chat()
        test_web_search_chat()
        test_image_generation()
        
        print("\n" + "=" * 50)
        print("All tests completed!")
        
    except Exception as e:
        print(f"\nError during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
