import base64
import requests
import re

def get_tags_from_image(image_path, api_key, api_base_url):
    """
    Reads an image, encodes it to base64, and sends it to the LLM API to extract tags.
    """
    try:
        with open(image_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode('utf-8')
            
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        
        # Decide the model based on the URL
        model = "gpt-4o-mini"
        if "maritaca" in api_base_url.lower() or "maritalk" in api_base_url.lower():
            model = "sabiazinho-4"
            
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Extraia todos os rótulos de texto desta imagem. Retorne APENAS uma lista separada por vírgulas com as palavras/frases encontradas. Não inclua nenhuma outra explicação ou formatação."
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 300
        }
        
        endpoint = api_base_url.rstrip('/')
        if not endpoint.endswith('chat/completions'):
            endpoint = f"{endpoint}/chat/completions"
            
        response = requests.post(endpoint, headers=headers, json=payload, timeout=45)
        
        if response.status_code != 200:
            raise Exception(f"API Error ({response.status_code}): {response.text}")
            
        response_json = response.json()
        content = response_json['choices'][0]['message']['content']
        
        # Parse the comma separated list
        words = [w.strip() for w in content.split(',')]
        
        # Clean tags: lowercase, replace spaces/hyphens with _, keep alphanumerics
        clean_tags = []
        for text in words:
            tag = re.sub(r'[^\w\s-]', '', text)
            tag = re.sub(r'[\s-]+', '_', tag.strip())
            tag = tag.lower()
            if tag:
                clean_tags.append(tag)
                
        return clean_tags
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise e
