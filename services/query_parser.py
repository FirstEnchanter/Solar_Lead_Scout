import json
import os
from openai import OpenAI
from dotenv import load_dotenv

# Load env from root
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_AG_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
load_dotenv(os.path.join(_AG_ROOT, ".env"))

CLIENT = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def parse_search_query(query_text: str):
    """
    Uses GPT-4o to parse a natural language real estate query into structured search parameters.
    """
    prompt = f"""
    You are a Real Estate Data Engineer. Parse the following user query into a structured JSON object for a Zillow search.
    
    Query: "{query_text}"
    
    Required JSON Schema:
    {{
      "location": "City, State",
      "min_price": int or null,
      "max_price": int or null,
      "beds": int or null,
      "baths": int or null,
      "property_type": "Houses|Condos|Townhomes|Land" or null,
      "zip_codes": ["list", "of", "zips"],
      "features": ["sunlight", "neighborhoods", "etc"]
    }}
    
    CRITICAL: For the "zip_codes" field, use your knowledge to provide a list of ALL valid residential ZIP codes for the requested city/neighborhood.
    """

    response = CLIENT.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "system", "content": "You are a specialized geocoder and parser. Return ONLY JSON."},
                  {"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    
    return json.loads(response.choices[0].message.content)

if __name__ == "__main__":
    test_query = "Find the best neighborhoods in Chesapeake, Virginia with houses 200-350k in value and good sun exposure"
    print(json.dumps(parse_search_query(test_query), indent=2))
