import os, json
from openai import OpenAI


OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def generate_packing_list(schema, city, preferences, forecast_days, advice, pollution):
    """Generate structured packing list"""
    system_prompt = (
        
        "You are an expert travel packing assistant. "
        "Return ONLY valid JSON that matches the provided JSON schema. "
        "Base items and reasons on the 3-day weather forecast and air quality."
    )

    # compose forecast summary
    forecast_lines = [
        f"{d['date']}: avg {d['avgTempC']}°C, wind {d['maxWindMs']} m/s, rain {d['rainMm']} mm"
        for d in forecast_days
    ]
    aqi_text = f"AQI {pollution.get('aqi')} - {pollution.get('status')}"
    if pollution.get("elevated"):
        aqi_text += "; elevated: " + ", ".join(p["pollutant"] for p in pollution["elevated"])

    user_prompt = (
        f"City: {city}\n"
        f"Trip length (days): {preferences.get('tripLengthDays')}\n"
        f"Activities: {', '.join(preferences.get('activities', []) or [])}\n"
        f"Temperature sensitivity: {preferences.get('tempSensitivity','normal')}\n"
        f"Carry-on only: {preferences.get('carryOnOnly')}\n"
        f"Health conditions: {', '.join(preferences.get('healthConditions', []) or [])}\n"
        f"Notes: {preferences.get('notes','')}\n\n"
        f"3-day forecast summaries:\n" + "\n".join(forecast_lines) + "\n"
        f"Umbrella: {'Yes' if advice.get('bringUmbrella') else 'No'}; "
        f"Temp band: {advice.get('tempBand')} "
        f"(min {advice['tempBandBasis'].get('min')}, max {advice['tempBandBasis'].get('max')})\n"
        f"Air quality: {aqi_text}\n"
    )

    print(user_prompt)

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                **schema,               
                # "strict": True          
            }
        }
    )

    # extract and parse model output
    try:
        content = response.choices[0].message.content
        return json.loads(content)
    except Exception as e:
        print("Failed to parse LLM output:", e)
        print("Raw response:", response)
        return None
