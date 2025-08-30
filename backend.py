import os
import requests
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from openai import OpenAI
from datetime import datetime
import json
from datetime import datetime, timedelta
from run_performance_analysis import run_analysis_for_owner


load_dotenv()
app = Flask(__name__)

# 🔐 Load API keys
HUBSPOT_TOKEN = os.getenv("HUBSPOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


# 🎯 Owner label-to-ID mapping
OWNER_MAP = {
    "Divij Wadhwa": "81151298",
    "divij wadhwa": "81151298",
    "Shagun Tyagi": "26693784",
    "Tushar Mittal": "45964886",
    "Yavanika Sharma": "51443636",
    "Ankit Rakhecha": "75406284",
    "Gourav Rathi": "76286666",
    "Vivek Mishra": "76420249",
    "Praneet Vajpayee": "76420252",
    "Manisha Mehani": "76420254",
    "Satish Valla": "76420257",
    "Dr. Ashvini Jakhar": "76420259",
    "Siddhartha Agarwal": "76420261",
    "Narinder Kakkar": "76420267",
    "Richa Malhan": "76420274",
    "Dheeraj Karki": "76420298",
    "Pulkit Garg": "76427044",
    "Sai Anusha": "76747606",
    "Riya Mandhan": "77791508",
    "Kuldeep Thakran": "78633331",
    "Kshitij Magre": "78633390",
    "Saurabh Jain": "78633391",
    "Piyush Kukreja": "79601223",
    "Lokesh Marwah": "79807296",
    "Nazrul Islam": "80078439",
    "Durgesh Kumawat": "80102798",
    "Shaikh Faraz Quamar": "80521827",
    "Vishal Labh": "80646448",
    "Nikhil Patle": "80940969",
    "Noyal Saharan": "80978396",
    "Sushma Chauhan": "81098157",
    "Siddharth Sharma": "81481361",
    "Prabhmeet Kaur": "81481362",
    "Nikhil Sharma": "81481363",
    "Kumar Anshuman": "81481364",
    "Rishikesh Tiwari": "81481365",
    "Ankur Malviya": "81481366",
    "Tarun Ramesh": "81481367",
    "Rudra Tamrakar": "81481368",
    "Rahul Pant": "81481369",
    "Rohan Baisoya": "81481370",
    "Bhupinder Singh": "81513348",
    "Falguni Ghosh": "82052050"
}

# 🤖 Initialize OpenAI
openai = OpenAI(api_key=OPENAI_API_KEY)

# 🔧 Headers
HEADERS = {
    "Authorization": f"Bearer {HUBSPOT_TOKEN}",
    "Content-Type": "application/json"
}


def safe_get(url, headers):
    try:
        return requests.get(url, headers=headers)
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return None


def format_timestamp(ts):
    try:
        if not ts:
            return ""
        if isinstance(ts, (int, float)) or str(ts).isdigit():
            return datetime.fromtimestamp(int(ts) / 1000).strftime("%Y-%m-%d %H:%M")
        if isinstance(ts, str):
            return datetime.fromisoformat(ts.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M")
        return ""
    except Exception:
        return ""


def fetch_deal_type_history(deal_id):
    url = f"https://api.hubapi.com/crm/v3/objects/deals/{deal_id}?propertiesWithHistory=deal_type__hot__warm___cold_"
    response = safe_get(url, HEADERS)
    print(f"🔍 Fetching deal type history for deal {deal_id} | Status: {response.status_code if response else 'None'}")
    if not response or response.status_code != 200:
        return []
    return [
        {
            "value": item.get("value"),
            "timestamp": format_timestamp(item.get("timestamp"))
        }
        for item in response.json()
        .get("propertiesWithHistory", {})
        .get("deal_type__hot__warm___cold_", [])
    ]


def process_query(user_query):
    print(f"📩 Received query: {user_query}")
    return f"✅ You asked: {user_query}. Here are the results (simulated)..."


from datetime import datetime, timedelta

def normalize_date_range(date_range):
    today = datetime.now()

    def parse_date(s):
        s = s.lower()
        if "today" in s:
            return today
        elif "yesterday" in s:
            return today - timedelta(days=1)
        elif "days ago" in s:
            num = int(s.split()[0])
            return today - timedelta(days=num)
        else:
            # fallback if already in YYYY-MM-DD
            return datetime.strptime(s, "%Y-%m-%d")

    from_date = parse_date(date_range.get("from"))
    to_date = parse_date(date_range.get("to"))

    return {
        "from": from_date.strftime("%Y-%m-%d"),
        "to": to_date.strftime("%Y-%m-%d")
    }



today = datetime.now().strftime("%Y-%m-%d")

def extract_query_info(user_query):
    print(f"🧠 Extracting info from query: {user_query}")

    today = datetime.today().strftime("%Y-%m-%d")
    
    prompt = f"""
Given a query about HubSpot deals, extract:
- intent: 'list_deals', 'summarize_notes', 'get_attribute', 'performance_report' ,etc.
- deal_name (optional)
- owner_name (optional)
- attribute (optional)
- filters: dictionary (optional)
- date_range (optional)

Today is {today}.

Return a single valid JSON object ONLY. Query: "{user_query}"
"""

    response = openai.chat.completions.create(
        model="gpt-4",
        messages=[
            {
                "role": "system",
                "content": f"""
You are a HubSpot data extraction assistant working for Prozo (a supply chain company). Your job is to extract structured data from natural language queries.

📌 Rules:
- ALWAYS return a top-level key `"intent"` with one of: "list_deals", "summarize_notes", "get_attribute"
- Based on query, also include one or more of:
    - "filters": [ ... ]
    - "deal_name": "<name>"
    - "attributes": ["..."]
    - "date_range": {{ "from": "YYYY-MM-DD", "to": "YYYY-MM-DD" }}

🎯 Intent examples:
- "show me all hot deals", "all hot deals of Falguni Ghosh" → intent: "list_deals" ,  owner_name: "Falguni Ghosh"
- "what's the status of Icraft Asia" → intent: "summarize_notes", deal_name: "Icraft Asia"
- "get owner and deal stage of PQR deal" → intent: "get_attribute", deal_name: "PQR", attributes: ["hubspot_owner_id", "dealstage"]
- "show me performance of Kuldeep Thakran" → intent: "performance_report", owner_name: "Kuldeep Thakran"


📚 Mapping rules:
- "hot deals", "cold deals", etc → filter on `"deal_type__hot__warm___cold_"`
- "marketing" , "ownhunt", "prozo management", "ad agency", "investor relations", "referral": → filter on `"source_of_the_deal"`
- Deal stages like "Onboarding Completed ", "Solution Design " , "rfi sent" , "agreement signed" ,"closed lost" ,"commercial shared" , "tech demo" etc → `"dealstage"`
- Owner names → `"hubspot_owner_id"` using your internal mapping
- "Deals from <source>" → `"source_of_the_deal"`
- Date filters like "created in last 2 days" → 
    "date_range": {{
        "from": "{(datetime.today() - timedelta(days=2)).strftime('%Y-%m-%d')}",
        "to": "{today}"
    }}

❗ Output ONLY valid JSON. No text, no comments, no explanation.
"""
            },
            {"role": "user", "content": prompt}
        ]
    )

    result = response.choices[0].message.content.strip()
    print(f"📤 GPT extracted: {result}")
    
    try:
        parsed = json.loads(result)

        # ✅ Normalize date range if present
        if "date_range" in parsed:
            parsed["date_range"] = normalize_date_range(parsed["date_range"])

        return parsed
    except json.JSONDecodeError as e:
        print(f"❌ JSON decode error: {e}")
        raise ValueError("Failed to parse GPT response as JSON.")



def search_deals(filters=None, date_range=None):
    print(f"🔎 Searching deals with filters: {filters}")
    url = "https://api.hubapi.com/crm/v3/objects/deals/search"
    required_properties = [
        "dealname", "dealstage", "amount", "hubspot_owner_id", "createdate",
        "hs_lastmodifieddate", "notes_last_updated",
        "deal_type__hot__warm___cold_", "hubspot_owner_assigneddate", "source_of_the_deal"
    ]

    filter_list = []

    # ✅ NEW: Normalize if filters is a dict
    if isinstance(filters, dict):
        filters = [
            {"property": k, "value": v.get("value"), "operator": v.get("operator", "EQ")}
            for k, v in filters.items()
        ]

    # 🗓️ Handle date_range if present
    if date_range:
        filter_list.append({
            "propertyName": "createdate",
            "operator": "BETWEEN",
            "value": date_range.get("from"),
            "highValue": date_range.get("to")
        })
        print(f"📅 Date range: from {date_range['from']} to {date_range['to']} → added to filters")

    # ✅ Build filter list
    for f in (filters or []):
        prop = f.get("property")
        val = f.get("value")

        if not prop or val is None:
            print(f"⚠️ Skipping invalid filter: {f}")
            continue

        # 🟢 Special handling for dealstage (list of values)
        if prop == "dealstage" and isinstance(val, list):
            filter_list.append({
                "propertyName": prop,
                "operator": "IN",
                "values": val
            })
        else:
            filter_list.append({
                "propertyName": prop,
                "operator": f.get("operator", "EQ"),
                "value": val
            })

    # ✅ Pagination support
    all_deals = []
    after = None

    while True:
        payload = {
            "filterGroups": [{"filters": filter_list}],
            "properties": required_properties,
            "limit": 100,   # max per HubSpot
        }
        if after:
            payload["after"] = after

        res = requests.post(url, headers=HEADERS, json=payload)
        res.raise_for_status()
        data = res.json()

        deals = data.get("results", [])
        for deal in deals:
            deal_id = deal.get("id")
            p = deal.get("properties", {})
            for key in ["createdate", "hubspot_owner_assigneddate", "notes_last_updated", "hs_lastmodifieddate"]:
                p[key] = format_timestamp(p.get(key))
            p["deal_type_history"] = fetch_deal_type_history(deal_id)
        all_deals.extend(deals)

        # 🔁 Check pagination
        after = data.get("paging", {}).get("next", {}).get("after")
        if not after:
            break

    print(f"✅ Found {len(all_deals)} deals.")
    return all_deals




def search_deal_by_name(deal_name):
    print(f"🔍 Looking up deal by name: {deal_name}")
    deals = search_deals(filters={"dealname": {"operator": "EQ", "value": deal_name}})
    return deals[0] if deals else None


def summarize_notes(deal_id):
    print(f"📝 Summarizing notes for deal: {deal_id}")
    url = f"https://api.hubapi.com/engagements/v1/engagements/associated/deal/{deal_id}/paged?limit=100"
    all_notes = []
    offset = 0
    has_more = True

    while has_more:
        res = requests.get(f"{url}&offset={offset}", headers=HEADERS)
        res.raise_for_status()
        data = res.json()
        for eng in data.get("results", []):
            note = eng.get("metadata", {}).get("body")
            if note:
                all_notes.append(note)
        has_more = data.get("hasMore", False)
        offset = data.get("offset", 0)

    combined = "\n\n".join(all_notes)
    if not combined:
        return "No notes found for this deal."

    summary = openai.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You summarize CRM notes into insights."},
            {"role": "user", "content": f"Summarize these notes:\n{combined}"}
        ]
    )
    return summary.choices[0].message.content.strip()


stage_map = {
    "rfi sent": [
        "995964754", "996081821", "996133679", "996089773", "998351470", "1032050961"
    ],
    "tech demo": [
        "996081822", "996133680", "998351471"
    ],
    "as is study done": [
        "995964755"
    ],
    "solution design": [
        "996085338", "996081823", "996133681", "996089774", "998351472"
    ],
    "commercial shared": [
        "996085339", "995921564", "995964759", "996089775", "998351473", "1032050962"
    ],
    "commercial negotiation": [
        "996085340", "995921565", "995964760", "996085345", "998351474", "1032050963"
    ],
    "commercial closed": [
        "996085342", "995921566", "995964761", "996085346", "998351475", "1032050964"
    ],
    "agreement signed": [
        "996085343", "995921567", "995964762", "996085347", "998316459", "1032050965"
    ],
    "onboarding completed": [
        "996085344", "995921568", "995964763", "996085348", "998316458", "1032050966"
    ],
    "closed lost": [
        "996089867", "996140196", "995964768", "995821842", "998351476", "1032050967"
    ]
}




# 🔁 Add at top of backend.py
nl_to_field_map = {
    "yes": ("tech_demo_completed", "true"),
    "no": ("tech_demo_completed", "false"),
    "sheet link": ("commercial_file_type", "Sheet Link"),
    "commercial upload": ("commercial_file_type", "Commercial Upload"),
    "blue dart express": ("working_with_service_provider_", "Blue Dart Express"),
    "fml": ("working_with_service_provider_", "FML"),
    "angel warehouing": ("working_with_service_provider_", "Angel Warehouing"),
    "tvs supply chain solutions": ("working_with_service_provider_", "TVS Supply Chain Solutions"),
    "delhivery": ("working_with_service_provider_", "Delhivery"),
    "tvs pro connect": ("working_with_service_provider_", "TVS Pro Connect"),
    "expressbees": ("working_with_service_provider_", "Expressbees"),
    "wareiq": ("working_with_service_provider_", "WareIQ"),
    "shiprocket": ("working_with_service_provider_", "Shiprocket"),
    "gati ltd": ("working_with_service_provider_", "Gati Ltd"),
    "db schenker": ("working_with_service_provider_", "DB Schenker"),
    "ecom express": ("working_with_service_provider_", "Ecom Express"),
    "allcargo gati ltd": ("working_with_service_provider_", "Allcargo Gati Ltd"),
    "quickshift": ("working_with_service_provider_", "Quickshift"),
    "indospace": ("working_with_service_provider_", "IndoSpace"),
    "aramex": ("working_with_service_provider_", "Aramex"),
    "dhl supply chain india": ("working_with_service_provider_", "DHL Supply Chain India"),
    "eshopbox": ("working_with_service_provider_", "Eshopbox"),
    "fedex india": ("working_with_service_provider_", "FedEx India"),
    "db schenker india": ("working_with_service_provider_", "DB Schenker India"),
    "tci": ("working_with_service_provider_", "TCI"),
    "yusen logistics": ("working_with_service_provider_", "Yusen Logistics"),
    "mahindra logistics": ("working_with_service_provider_", "Mahindra Logistics"),
    "future supply chain solutions": ("working_with_service_provider_", "Future Supply Chain Solutions"),
    "dp world": ("working_with_service_provider_", "DP World"),
    "safexpress": ("working_with_service_provider_", "Safexpress"),
    "emiza": ("working_with_service_provider_", "Emiza"),
    "ekart": ("winning_competitor_for_d2c_freight", "Ekart"),
    "holisol": ("warehouse_competitor", "Holisol"),
    "others": ("working_with_service_provider_", "Others"),
    "self": ("current_3pl_providers_for_warehouses", "Self"),
    "dtdc": ("winning_competitor_for_d2c_freight", "DTDC"),
    "india post": ("winning_competitor_for_d2c_freight", "India Post"),
    "shadowfax": ("winning_competitor_for_ptl_freight", "Shadowfax"),
    "shiprocket (aggregator)": ("winning_competitor_for_d2c_freight", "Shiprocket (Aggregator)"),
    "vamaship (aggregator)": ("winning_competitor_for_d2c_freight", "Vamaship (Aggregator)"),
    "pickrr (aggregator)": ("winning_competitor_for_d2c_freight", "Pickrr (Aggregator)"),
    "ithink logistics (aggregator)": ("winning_competitor_for_d2c_freight", "iThink Logistics (Aggregator)"),
    "gojavas": ("winning_competitor_for_d2c_freight", "GoJavas"),
    "dhl express india": ("winning_competitor_for_d2c_freight", "DHL Express India"),
    "safeexpress": ("winning_competitor_for_d2c_freight", "SafeExpress"),
    "tnt express": ("winning_competitor_for_d2c_freight", "TNT Express"),
    "wow express": ("winning_competitor_for_d2c_freight", "Wow Express"),
    "nimbuspost (aggregator)": ("winning_competitor_for_d2c_freight", "NimbusPost (Aggregator)"),
    "loginext (aggregator with analytics capabilities)": ("winning_competitor_for_d2c_freight", "LogiNext (Aggregator with analytics capabilities)"),
    "trackon": ("winning_competitor_for_d2c_freight", "TrackOn"),
    "wefast (borzo)": ("winning_competitor_for_d2c_freight", "WeFast (Borzo)"),
    "xpressbees": ("winning_competitor_for_d2c_freight", "Xpressbees"),
    "mumbai": ("warehouse_location__space_requirement_", "Mumbai"),
    "delhi": ("warehouse_location_3__space_requirement_", "Delhi"),
    "bengaluru": ("warehouse_location_4__space_requirement_", "Banglore"),
    "hyderabad": ("warehouse_location__space_requirement_", "Hyderabad"),
    "ahmedabad": ("warehouse_location_3__space_requirement_", "Ahmedabad"),
    "chennai": ("warehouse_location__space_requirement_", "Chennai"),
    "kolkata": ("warehouse_location__space_requirement_", "Kolkata"),
    "surat": ("warehouse_location_3__space_requirement_", "Surat"),
    "pune": ("warehouse_location__space_requirement_", "Pune"),
    "jaipur": ("warehouse_location__space_requirement_", "Jaipur"),
    "lucknow": ("warehouse_location__space_requirement_", "Lucknow"),
    "kanpur": ("warehouse_location_3__space_requirement_", "Kanpur"),
    "nagpur": ("deal_meeting_city", "Nagpur"),
    "indore": ("deal_meeting_city", "Indore"),
    "gurugram": ("warehouse_location__space_requirement_", "Gurugram"),
    "bhopal": ("deal_meeting_city", "Bhopal"),
    "visakhapatnam": ("warehouse_location_3__space_requirement_", "Visakhapatnam"),
    "patna": ("warehouse_location_3__space_requirement_", "Patna"),
    "vadodara": ("warehouse_location_3__space_requirement_", "Vadodara"),
    "ludhiana": ("warehouse_location_3__space_requirement_", "Ludhiana"),
    "agra": ("warehouse_location_3__space_requirement_", "Agra"),
    "nashik": ("deal_meeting_city", "Nashik"),
    "meerut": ("deal_meeting_city", "Meerut"),
    "rajkot": ("deal_meeting_city", "Rajkot"),
    "varanasi": ("deal_meeting_city", "Varanasi"),
    "srinagar": ("deal_meeting_city", "Srinagar"),
    "aurangabad": ("deal_meeting_city", "Aurangabad"),
    "dhanbad": ("deal_meeting_city", "Dhanbad"),
    "amritsar": ("warehouse_location_3__space_requirement_", "Amritsar"),
    "navi mumbai": ("deal_meeting_city", "Navi Mumbai"),
    "allahabad": ("warehouse_location", "Allahabad"),
    "gwalior": ("deal_meeting_city", "Gwalior"),
    "jabalpur": ("deal_meeting_city", "Jabalpur"),
    "coimbatore": ("warehouse_location", "Coimbatore"),
    "vijayawada": ("deal_meeting_city", "Vijayawada"),
    "jodhpur": ("warehouse_location_3__space_requirement_", "Jodhpur"),
    "raipur": ("warehouse_location", "Raipur"),
    "kota": ("deal_meeting_city", "Kota"),
    "guwahati": ("warehouse_location_3__space_requirement_", "Guwahati"),
    "chandigarh": ("warehouse_location_3__space_requirement_", "Chandigarh"),
    "solapur": ("deal_meeting_city", "Solapur"),
    "bareilly": ("deal_meeting_city", "Bareilly"),
    "mysuru": ("deal_meeting_city", "Mysuru"),
    "tiptur": ("deal_meeting_city", "Tiptur"),
    "noida": ("warehouse_location_3__space_requirement_", "Noida"),
    "udaipur": ("deal_meeting_city", "Udaipur"),
    "palghar": ("deal_meeting_city", "Palghar"),
    "karnal": ("deal_meeting_city", "Karnal"),
    "jhasi": ("deal_meeting_city", "jhasi"),
    "hisar": ("deal_meeting_city", "Hisar"),
    "faridabad": ("warehouse_location_3__space_requirement_", "Faridabad"),
    "bikaner": ("deal_meeting_city", "Bikaner"),
    "panchkula": ("deal_meeting_city", "Panchkula"),
    "ghaziabad": ("warehouse_location_3__space_requirement_", "Ghaziabad"),
    "kochi": ("warehouse_location_3__space_requirement_", "Kochi"),
    "zirakpur": ("deal_meeting_city", "Zirakpur"),
    "hassana": ("deal_meeting_city", "Hassana"),
    "ambala": ("deal_meeting_city", "Ambala"),
    "prozo employee": ("deal_source_sub_category", "Prozo Employee"),
    "prozo alumni": ("deal_source_sub_category", "Prozo Alumni"),
    "prozo client": ("deal_source_sub_category", "Prozo Client"),
    "email marketing": ("hs_analytics_source", "EMAIL_MARKETING"),
    "google ads": ("deal_source_sub_category", "Google Ads"),
    "facebook / insta ads": ("deal_source_sub_category", "Facebook / Insta Ads"),
    "cro": ("deal_source_sub_category", "CRO"),
    "ceo": ("deal_source_sub_category", "CEO"),
    "coo": ("deal_source_sub_category", "COO"),
    "cto": ("deal_source_sub_category", "CTO"),
    "cfo": ("deal_source_sub_category", "CFO"),
    "unicommerce": ("deal_source_sub_category", "Unicommerce"),
    "chatbot": ("deal_source_sub_category", "Chatbot"),
    "import": ("deal_source_sub_category", "Import"),
    "form fill": ("deal_source_sub_category", "Form Fill"),
    "merito": ("deal_source_sub_category", "Merito"),
    "marketing (own hunt)": ("deal_source_sub_category", "Marketing (Own Hunt)"),
    "whatsapp marketing (fb)": ("deal_source_sub_category", "WhatsApp Marketing (FB)"),
    "whatsapp marketing (aisensy)": ("deal_source_sub_category", "WhatsApp Marketing (AiSensy)"),
    "crp enterprises": ("deal_source_sub_category", "CRP Enterprises"),
    "hot": ("deal_type__hot__warm___cold_", "true"),
    "warm": ("deal_type__hot__warm___cold_", "false"),
    "cold": ("deal_type__hot__warm___cold_", "Cold"),
    "hibernating": ("deal_type__hot__warm___cold_", "Hibernating"),
    "new business": ("dealtype", "newbusiness"),
    "existing business": ("dealtype", "existingbusiness"),
    "tci freight": ("winning_competitor_for_ptl_freight", "TCI Freight"),
    "varuna logistics": ("winning_competitor_for_ptl_freight", "Varuna Logistics"),
    "dtdc freight": ("winning_competitor_for_ptl_freight", "DTDC Freight"),
    "vrl logistics": ("winning_competitor_for_ptl_freight", "VRL Logistics"),
    "allcargo logistics": ("winning_competitor_for_ptl_freight", "Allcargo Logistics"),
    "kerry indev express": ("winning_competitor_for_ptl_freight", "Kerry Indev Express"),
    "om logistics": ("winning_competitor_for_ptl_freight", "Om Logistics"),
    "shree tirupati courier services": ("winning_competitor_for_ptl_freight", "Shree Tirupati Courier Services"),
    "professional couriers (cargo)": ("winning_competitor_for_ptl_freight", "Professional Couriers (Cargo)"),
    "blowhorn": ("winning_competitor_for_ptl_freight", "Blowhorn"),
    "speedage express cargo": ("winning_competitor_for_ptl_freight", "Speedage Express Cargo"),
    "vrl movers": ("winning_competitor_for_ptl_freight", "VRL Movers"),
    "agarwal packers and movers (cargo division)": ("winning_competitor_for_ptl_freight", "Agarwal Packers and Movers (Cargo Division)"),
    "navata road transport": ("winning_competitor_for_ptl_freight", "Navata Road Transport"),
    "atlas logistics": ("winning_competitor_for_ptl_freight", "Atlas Logistics"),
    "emiza supply chain services": ("winning_competitor_for_ptl_freight", "Emiza Supply Chain Services"),
    "v-trans india ltd": ("winning_competitor_for_ptl_freight", "V-Trans India Ltd"),
    "self managed": ("existing_warehousing_partner", "Self Managed"),
    "link": ("signed_agreement_file_type", "Link"),
    "upload": ("signed_agreement_file_type", "Upload"),
    "1 location": ("how_many_warehouse_location_", "Warehouse 1"),
    "2 locations": ("how_many_warehouse_location_", "Warehouse 2"),
    "3 locations": ("how_many_warehouse_location_", "Warehouse 3"),
    "4 locations": ("how_many_warehouse_location_", "Warehouse 4"),
    "organic search": ("hs_analytics_source", "ORGANIC_SEARCH"),
    "paid search": ("hs_analytics_source", "PAID_SEARCH"),
    "organic social": ("hs_analytics_source", "SOCIAL_MEDIA"),
    "referrals": ("hs_analytics_source", "REFERRALS"),
    "other campaigns": ("hs_analytics_source", "OTHER_CAMPAIGNS"),
    "direct traffic": ("hs_analytics_source", "DIRECT_TRAFFIC"),
    "offline sources": ("hs_analytics_source", "OFFLINE"),
    "paid social": ("hs_analytics_source", "PAID_SOCIAL"),
    "channel": ("hs_associated_deal_registration_deal_type", "CHANNEL"),
    "best partner wins": ("hs_associated_deal_registration_deal_type", "BEST_PARTNER_WINS"),
    "partner assisted": ("hs_associated_deal_registration_deal_type", "DIFM"),
    "partner sourced": ("hs_associated_deal_registration_deal_type", "COLLAB"),
    "partner sourced or assisted": ("hs_associated_deal_registration_deal_type", "COLLAB_OR_DIFM"),
    "additional portal": ("hs_associated_deal_registration_product_interests", "Additional Portal"),
    "ads add-on": ("hs_associated_deal_registration_product_interests", "Ads Add-On"),
    "brand domain": ("hs_associated_deal_registration_product_interests", "Brand Domain"),
    "calculated properties limit increase": ("hs_associated_deal_registration_product_interests", "Calculated Properties Limit Increase"),
    "content hub enterprise": ("hs_associated_deal_registration_product_interests", "Content Hub Enterprise"),
    "content hub professional": ("hs_associated_deal_registration_product_interests", "Content Hub Professional"),
    "content hub starter": ("hs_associated_deal_registration_product_interests", "Content Hub Starter"),
    "cms enterprise": ("hs_associated_deal_registration_product_interests", "CMS Enterprise"),
    "cms professional": ("hs_associated_deal_registration_product_interests", "CMS Professional"),
    "cms starter": ("hs_associated_deal_registration_product_interests", "HubSpot CMS"),
    "crm contact records limit increase": ("hs_associated_deal_registration_product_interests", "CRM Contact Records Limit Increase"),
    "crm object limit increase": ("hs_associated_deal_registration_product_interests", "CRM Object Limit Increase"),
    "crm suite enterprise": ("hs_associated_deal_registration_product_interests", "CRM Suite Enterprise"),
    "crm suite professional": ("hs_associated_deal_registration_product_interests", "CRM Suite Professional"),
    "crm suite starter": ("hs_associated_deal_registration_product_interests", "CRM Suite Starter"),
    "custom properties limit increase": ("hs_associated_deal_registration_product_interests", "Custom Properties Limit Increase"),
    "custom ssl": ("hs_associated_deal_registration_product_interests", "Custom SSL"),
    "dedicated ip": ("hs_associated_deal_registration_product_interests", "Dedicated IP"),
    "marketing+ enterprise": ("hs_associated_deal_registration_product_interests", "Marketing+ Enterprise"),
    "marketing+ professional": ("hs_associated_deal_registration_product_interests", "Marketing+ Professional"),
    "marketing hub enterprise": ("hs_associated_deal_registration_product_interests", "Marketing Hub Enterprise"),
    "marketing hub professional": ("hs_associated_deal_registration_product_interests", "Marketing Hub Professional"),
    "marketing hub starter": ("hs_associated_deal_registration_product_interests", "Marketing Hub Starter"),
    "marketing sms add-on": ("hs_associated_deal_registration_product_interests", "Marketing SMS Add-On"),
    "marketing sms limit increase": ("hs_associated_deal_registration_product_interests", "Marketing SMS Limit Increase"),
    "monthly consulting": ("hs_associated_deal_registration_product_interests", "Monthly Consulting"),
    "ongoing consulting": ("hs_associated_deal_registration_product_interests", "Ongoing Consulting"),
    "operations hub enterprise": ("hs_associated_deal_registration_product_interests", "Operations Hub Enterprise"),
    "operations hub professional": ("hs_associated_deal_registration_product_interests", "Operations Hub Professional"),
    "operations hub starter": ("hs_associated_deal_registration_product_interests", "Operations Hub Starter"),
    "premium consulting": ("hs_associated_deal_registration_product_interests", "Premium Consulting"),
    "reporting add-on": ("hs_associated_deal_registration_product_interests", "Reporting Add-On"),
    "sales hub enterprise": ("hs_associated_deal_registration_product_interests", "Sales Hub Enterprise"),
    "sales hub professional": ("hs_associated_deal_registration_product_interests", "Sales Hub Professional"),
    "sales hub starter": ("hs_associated_deal_registration_product_interests", "Sales Hub Starter"),
    "service hub enterprise": ("hs_associated_deal_registration_product_interests", "Service Hub Enterprise"),
    "service hub professional": ("hs_associated_deal_registration_product_interests", "Service Hub Professional"),
    "service hub starter": ("hs_associated_deal_registration_product_interests", "Service Hub Starter"),
    "solutions partner": ("hs_associated_deal_registration_product_interests", "Solutions Partner"),
    "solutions provider": ("hs_associated_deal_registration_product_interests", "Solutions Provider"),
    "technical consulting": ("hs_associated_deal_registration_product_interests", "Technical Consulting"),
    "transactional email": ("hs_associated_deal_registration_product_interests", "Transactional Email"),
    "100 breeze intelligence credits": ("hs_associated_deal_registration_product_interests", "100 Breeze Intelligence Credits"),
    "1000 breeze intelligence credits": ("hs_associated_deal_registration_product_interests", "1000 Breeze Intelligence Credits"),
    "10000 breeze intelligence credits": ("hs_associated_deal_registration_product_interests", "10000 Breeze Intelligence Credits"),
    "breeze intelligence backfill enrichment": ("hs_associated_deal_registration_product_interests", "Breeze Intelligence Backfill Enrichment"),
    "smart crm professional": ("hs_associated_deal_registration_product_interests", "Smart CRM Professional"),
    "smart crm enterprise": ("hs_associated_deal_registration_product_interests", "Smart CRM Enterprise"),
    "hubspot committed credits (auto-upgrade)": ("hs_associated_deal_registration_product_interests", "HubSpot Committed Credits (Auto-upgrade)"),
    "starter customer platform": ("hs_associated_deal_registration_product_interests", "Starter Customer Platform"),
    "professional customer platform": ("hs_associated_deal_registration_product_interests", "Professional Customer Platform"),
    "enterprise customer platform": ("hs_associated_deal_registration_product_interests", "Enterprise Customer Platform"),
    "core seats starter": ("hs_associated_deal_registration_product_interests", "Core Seats Starter"),
    "core seats professional": ("hs_associated_deal_registration_product_interests", "Core Seats Professional"),
    "core seats enterprise": ("hs_associated_deal_registration_product_interests", "Core Seats Enterprise"),
    "total contract value": ("hs_deal_amount_calculation_preference", "TCV"),
    "annual recurring revenue": ("hs_deal_amount_calculation_preference", "ARR"),
    "monthly recurring revenue": ("hs_deal_amount_calculation_preference", "MRR"),
    "custom": ("hs_deal_amount_calculation_preference", "CUSTOM"),
    "not forecasted": ("hs_manual_forecast_category", "OMIT"),
    "pipeline": ("hs_manual_forecast_category", "PIPELINE"),
    "best case": ("hs_manual_forecast_category", "BEST_CASE"),
    "commit": ("hs_manual_forecast_category", "COMMIT"),
    "closed won": ("hs_manual_forecast_category", "CLOSED"),
    "call": ("hs_notes_next_activity_type", "CALL"),
    "conversation session": ("hs_notes_next_activity_type", "CONVERSATION_SESSION"),
    "email reply from contact": ("hs_notes_next_activity_type", "INCOMING_EMAIL"),
    "email sent to contact": ("hs_notes_next_activity_type", "EMAIL"),
    "forwarded email": ("hs_notes_next_activity_type", "FORWARDED_EMAI"),
    "linkedin message": ("hs_notes_next_activity_type", "LINKEDIN_MESSAGE"),
    "meeting": ("hs_notes_next_activity_type", "MEETING"),
    "note": ("hs_notes_next_activity_type", "NOTE"),
    "postal mail": ("hs_notes_next_activity_type", "POSTAL_MAIL"),
    "publishing task": ("hs_notes_next_activity_type", "PUBLISHING_TASK"),
    "sms": ("hs_notes_next_activity_type", "SMS"),
    "task": ("hs_notes_next_activity_type", "TASK"),
    "whatsapp": ("hs_notes_next_activity_type", "WHATS_APP"),
    "low": ("hs_priority", "low"),
    "medium": ("hs_priority", "medium"),
    "high": ("hs_priority", "high"),
    "apparel & fashion": ("product_category", "Apparel & Fashion"),
    "food & beverages": ("product_category", "Food & Beverages"),
    "automotive": ("product_category", "Automotive"),
    "electronics and fmed (fast-moving electrical devices)": ("product_category", "Electronics and FMED (Fast-Moving Electrical Devices)"),
    "personal care product manufacturing": ("product_category", "Personal Care Product Manufacturing"),
    "furniture and home furnishings": ("product_category", "Furniture and Home Furnishings"),
    "health, wellness & fitness": ("product_category", "Health, Wellness & Fitness"),
    "pharmaceuticals": ("product_category", "Pharmaceuticals"),
    "cosmetics and beauty": ("product_category", "Cosmetics and Beauty"),
    "textiles": ("product_category", "Textiles"),
    "manufacturing": ("product_category", "Manufacturing"),
    "retail": ("product_category", "Retail"),
    "education": ("product_category", "Education"),
    "sporting goods": ("product_category", "Sporting Goods"),
    "marketplace": ("product_category", "Marketplace"),
    "chemicals": ("product_category", "Chemicals"),
    "farming": ("product_category", "Farming"),
    "aerospace": ("product_category", "Aerospace"),
    "renewable energy": ("product_category", "Renewable Energy"),
    "luxury goods and jewelry": ("product_category", "Luxury Goods and Jewelry"),
    "hospitality": ("product_category", "Hospitality"),
    "banking": ("product_category", "Banking"),
    "home decor": ("product_category", "Home decor"),
    "industrial goods": ("product_category", "Industrial Goods"),
    "technology": ("product_category", "Technology"),
    "construction": ("product_category", "Construction"),
    "pet / animal food": ("product_category", "Pet / animal Food"),
    "financial services": ("product_category", "Financial Services"),
    "packaging": ("product_category", "Packaging"),
    "toys": ("product_category", "Toys"),
    "medical equipment manufacturing": ("product_category", "Medical Equipment Manufacturing"),
    "plastics products": ("product_category", "Plastics Products"),
    "fmcg (fast-moving consumer goods)": ("product_category", "FMCG (Fast-Moving Consumer Goods)"),
    "steel": ("product_category", "Steel"),
    "entertainment": ("product_category", "Entertainment"),
    "it services": ("product_category", "IT Services"),
    "artificial intelligence/ software": ("product_category", "Artificial Intelligence/ Software"),
    "supply chain & logistics": ("product_category", "Supply Chain & Logistics"),
    "real estate": ("product_category", "Real Estate"),
    "hospitals and health care": ("product_category", "Hospitals and Health Care"),
    "cookware": ("product_category", "Cookware"),
    "energy": ("product_category", "Energy"),
    "oil and gas": ("product_category", "Oil and Gas"),
    "engineering": ("product_category", "Engineering"),
    "telecommunications": ("product_category", "Telecommunications"),
    "fertilizers": ("product_category", "Fertilizers"),
    "cement": ("product_category", "Cement"),
    "sanitaryware": ("product_category", "Sanitaryware"),
    "bag & luggage": ("product_category", "Bag & Luggage"),
    "mining": ("product_category", "Mining"),
    "paper": ("product_category", "Paper"),
    "insurance": ("product_category", "Insurance"),
    "semiconductor": ("product_category", "Semiconductor"),
    "waste management": ("product_category", "Waste Management"),
    "mobile apps": ("product_category", "Mobile Apps"),
    "venture capital": ("product_category", "Venture Capital"),
    "consulting": ("product_category", "Consulting"),
    "framing": ("product_category", "Framing"),
    "power": ("product_category", "Power"),
    "biotechnology": ("product_category", "Biotechnology"),
    "airlines": ("product_category", "Airlines"),
    "trading": ("product_category", "Trading"),
    "marketing": ("source_of_the_deal", "Marketing"),
    "human resources": ("product_category", "Human Resources"),
    "tour and travel": ("product_category", "Tour and Travel"),
    "advertising": ("product_category", "Advertising"),
    "e-sports": ("product_category", "E-sports"),
    "aluminium": ("product_category", "Aluminium"),
    "automotive components": ("product_category", "Automotive Components"),
    "agriculture": ("product_category", "Agriculture"),
    "supply chain": ("product_category", "Supply Chain"),
    "face to face meeting required": ("leadership_intervention_required", "Face to Face Meeting Required"),
    "call is required": ("leadership_intervention_required", "Call is Required"),
    "virtual meeting required": ("leadership_intervention_required", "Virtual Meeting Required"),
    "whatsapp message required": ("leadership_intervention_required", "Whatsapp Message Required"),
    "banglore": ("warehouse_location__space_requirement_", "Banglore"),
    "bhiwandi": ("warehouse_location", "Bhiwandi"),
    "commercial expectation.": ("reasons_for_loss_ptl_freight", "Commercial Expectation."),
    "existing footprint not available.": ("loss_reasons", "Existing Footprint not available."),
    "preference to existing 3pl partner": ("loss_reasons", "Preference to existing 3PL partner"),
    "non-palatable agreement clauses/ penalty led agreements": ("reasons_for_loss_ptl_freight", "Non-palatable agreement clauses/ Penalty led agreements"),
    "large rfq, punching above the weight": ("reasons_for_loss_ptl_freight", "Large RFQ, punching above the weight"),
    "category play - n/a": ("reasons_for_loss_ptl_freight", "Category Play - N/A"),
    "real estate sourcing issue": ("loss_reasons", "Real Estate Sourcing Issue"),
    "negative market feedback": ("reasons_for_loss_ptl_freight", "Negative Market Feedback"),
    "poor quality warehouse visit / unhappy with warehousing setup": ("loss_reasons", "Poor quality warehouse visit / Unhappy with warehousing setup"),
    "others (% of rev based contracts/ hazardous & inflammable goods/storage contracts etc.)": ("reasons_for_loss_ptl_freight", "Others (% of Rev based contracts/ Hazardous & Inflammable Goods/storage contracts etc.)"),
    "prozo don't want to onboard": ("loss_reasons", "Prozo don't want to onboard"),
    "brand is non responsive": ("reasons_for_loss_ptl_freight", "Brand is non responsive"),
    "doen't know the exact reason": ("reasons_for_loss_ptl_freight", "Doen't know the exact reason"),
    "1": ("total_warehouses_pan_india", "1"),
    "2": ("total_warehouses_pan_india", "2"),
    "3": ("total_warehouses_pan_india", "3"),
    "4": ("total_warehouses_pan_india", "4"),
    "5": ("total_warehouses_pan_india", "5"),
    "5-10": ("total_warehouses_pan_india", "5-10"),
    "greater than 10": ("total_warehouses_pan_india", "Greater Than 10"),
    "in-house": ("previous_service_provider", "In-House"),
    "new location expansion:": ("previous_service_provider", "New Location Expansion:"),
    "working with service provider": ("previous_service_provider", "Working with Service Provider"),
    "wms": ("tech_platform", "WMS"),
    "oms": ("tech_platform", "OMS"),
    "fc_blr_hoskote": ("shared_warehouse_location_4", "FC_BLR_Hoskote"),
    "fc_blr_hoskote2": ("shared_warehouse_location_4", "FC_BLR_Hoskote2"),
    "fc_bwd_infinity": ("shared_warehouse_location_4", "FC_BWD_Infinity"),
    "fc_bwd_sairaj": ("shared_warehouse_location_4", "FC_BWD_Sairaj"),
    "fc_chennai": ("shared_warehouse_location_4", "FC_Chennai"),
    "fc_ggn_all cargo": ("shared_warehouse_location_4", "FC_GGN_All Cargo"),
    "fc_ggn_farukhnagar": ("shared_warehouse_location_4", "FC_GGN_Farukhnagar"),
    "fc_hyd_nacharam_2": ("shared_warehouse_location_4", "FC_HYD_Nacharam_2"),
    "fc_kol_prospace": ("shared_warehouse_location_4", "FC_KOL_ProSpace"),
    "fc_lucknow": ("shared_warehouse_location_4", "FC_Lucknow"),
    "fc_noi_ecotech": ("shared_warehouse_location_4", "FC_NOI_Ecotech"),
    "fc_noi_badhpura": ("shared_warehouse_location_4", "FC_NOI_Badhpura"),
    "fc_noi_dhoommanikpur": ("shared_warehouse_location_4", "FC_NOI_DhoomManikpur"),
    "fc_ggn_farukhnagar_3": ("shared_warehouse_location_4", "FC_GGN_Farukhnagar_3"),
    "fc_chennai_2": ("shared_warehouse_location_4", "FC_Chennai_2"),
    "fc_bwd_millenium": ("shared_warehouse_location_4", "FC_BWD_Millenium"),
    "fc_blr_hoskote3": ("shared_warehouse_location_4", "FC_BLR_Hoskote3"),
    "fc_ggn_farukhnagar_4": ("shared_warehouse_location_4", "FC_GGN_Farukhnagar_4"),
    "fc_kol_global": ("shared_warehouse_location_4", "FC_KOL_Global"),
    "fc_ggn_farukhnagar_5": ("shared_warehouse_location_4", "FC_GGN_Farukhnagar_5"),
    "preference to existing partner": ("reasons_for_loss_ptl_freight", "Preference to existing Partner"),
    "prozo management": ("source_of_the_deal", "Prozo Management"),
    "partnership": ("source_of_the_deal", "Partnership"),
    "ad agency": ("source_of_the_deal", "Ad Agency"),
    "investor relations": ("source_of_the_deal", "Investor Relations"),
    "referral": ("source_of_the_deal", "Referral"),
    "own hunt": ("source_of_the_deal", "Own Hunt"),
    "deepening": ("win_reason__dropdown__freight", "Deepening"),
    "control tower": ("tech_platform", "Control Tower"),
    "b2b": ("type_of_business", "B2B"),
    "b2c": ("type_of_business", "B2C"),
    "d2c": ("type_of_business", "D2C"),
    "e2e": ("type_of_business", "E2E"),
    "dedicated": ("warehouse_type", "Dedicated"),
    "managed": ("warehouse_type", "Managed"),
    "shared": ("warehouse_type", "Shared"),
    "same as above": ("updated_commercial_details", "Same as Above"),
    "changed": ("updated_commercial_details", "Changed"),
    "postpaid": ("wallet_type", "Postpaid"),
    "prepaid": ("wallet_type", "Prepaid"),
    "hosur": ("warehouse_location__space_requirement_", "Hosur"),
    "vizag": ("warehouse_location", "Vizag"),
    "bhubaneswar": ("warehouse_location", "Bhubaneswar"),
    "cuttak": ("warehouse_location", "Cuttak"),
    "ranchi": ("warehouse_location", "Ranchi"),
    "haridwar": ("warehouse_location_3__space_requirement_", "Haridwar"),
    "other": ("warehouse_location_2__space_requirement___cloned_", "Other"),
    "delhi/noida": ("warehouse_location__space_requirement_", "Delhi/Noida"),
    "1 warehouse": ("warehouse_space_required", "Warehouse 1"),
    "2 warehouses": ("warehouse_space_required", "Warehouse 2"),
    "3 warehouses": ("warehouse_space_required", "Warehouse 3"),
    "4 warehouses": ("warehouse_space_required", "Warehouse 4"),
    "0-500 grams": ("weight_category", "0-500 Grams"),
    "500 -1kg": ("weight_category", "500 -1KG"),
    "1-2 kg": ("weight_category", "1-2 KG"),
    "2-5 kg": ("weight_category", "2-5 KG"),
    "5-10 kg": ("weight_category", "5-10 KG"),
    ">10kg": ("weight_category", ">10KG"),
    "pricing & commercials": ("win_reason__dropdown__freight", "Pricing & Commercials"),
    "stakeholder management": ("win_reason__dropdown__freight", "Stakeholder Management"),
    "strong end to end capabilities": ("win_reason__dropdown__freight", "Strong end to end capabilities"),
    "best tech offering": ("win_reason__dropdown__freight", "Best Tech Offering"),
    "pan india reach": ("win_reason__dropdown__freight", "Pan India Reach"),
    "transparency": ("win_reason__dropdown__freight", "Transparency"),
    "operations (services and tat)": ("win_reason__dropdown__freight", "Operations (Services and TAT)"),
    "best wh facilities": ("win_reason__dropdown__freight", "Best WH Facilities"),
    "RFI Sent (Warehousing Pipeline)": ("dealstage", "995964754"),
     "As is Study Done (Warehousing Pipeline)": ("dealstage", "995964755"),
     "Solution Design (Warehousing Pipeline)": ("dealstage", "996085338"),
     "Commercial Shared (Warehousing Pipeline)": ("dealstage", "996085339"),
     "Commercial Negotiation (Warehousing Pipeline)": ("dealstage", "996085340"),
     "Prozo Warehouse Visit (Warehousing Pipeline)": ("dealstage", "996085341"),
     "Commercial Closed / Agreement Initiated (Warehousing Pipeline)": ("dealstage", "996085342"),
     "Agreement Signed (Warehousing Pipeline)": ("dealstage", "996085343"),
     "Onboarding Completed (Warehousing Pipeline)": ("dealstage", "996085344"),
     "Closed Lost (Warehousing Pipeline)": ("dealstage", "996089867"),
     "RFI Sent (D2C Freight Pipeline)": ("dealstage", "996081821"),
     "Tech Demo (D2C Freight Pipeline)": ("dealstage", "996081822"),
     "Solution Design (D2C Freight Pipeline)": ("dealstage", "996081823"),
     "Commercial Shared (D2C Freight Pipeline)": ("dealstage", "995921564"),
     "Commercial Negotiation (D2C Freight Pipeline)": ("dealstage", "995921565"),
     "Commercial Closed / Agreement Initiated (D2C Freight Pipeline)": ("dealstage", "995921566"),
     "Agreement Signed (D2C Freight Pipeline)": ("dealstage", "995921567"),
     "Onboarding Completed (D2C Freight Pipeline)": ("dealstage", "995921568"),
     "Closed Lost (D2C Freight Pipeline)": ("dealstage", "996140196"),
     "RFI Sent (Tech Pipeline)": ("dealstage", "996133679"),
     "Tech Demo (Tech Pipeline)": ("dealstage", "996133680"),
     "Solution Design (Tech Pipeline)": ("dealstage", "996133681"),
     "Commercial Shared (Tech Pipeline)": ("dealstage", "995964759"),
     "Commercial Negotiation (Tech Pipeline)": ("dealstage", "995964760"),
     "Commercial Closed / Agreement Initiated (Tech Pipeline)": ("dealstage", "995964761"),
     "Agreement Signed (Tech Pipeline)": ("dealstage", "995964762"),
     "Onboarding Completed (Tech Pipeline)": ("dealstage", "995964763"),
     "Closed Lost (Tech Pipeline)": ("dealstage", "995964768"),
     "RFI Sent (Packaging Pipeline)": ("dealstage", "996089773"),
     "Solution Design (Packaging Pipeline)": ("dealstage", "996089774"),
     "Commercial Shared (Packaging Pipeline)": ("dealstage", "996089775"),
     "Commercial Negotiation (Packaging Pipeline)": ("dealstage", "996085345"),
     "Commercial Closed / Agreement Initiated (Packaging Pipeline)": ("dealstage", "996085346"),
     "Agreement Signed (Packaging Pipeline)": ("dealstage", "996085347"),
     "Onboarding Completed (Packaging Pipeline)": ("dealstage", "996085348"),
     "Closed Lost (Packaging Pipeline)": ("dealstage", "995821842"),
     "RFI Sent (PTL Freight Pipeline)": ("dealstage", "998351470"),
     "Tech Demo (PTL Freight Pipeline)": ("dealstage", "998351471"),
     "Solution Design (PTL Freight Pipeline)": ("dealstage", "998351472"),
     "Commercial Shared (PTL Freight Pipeline)": ("dealstage", "998351473"),
     "Commercial Negotiation (PTL Freight Pipeline)": ("dealstage", "998351474"),
     "Commercial Closed / Agreement Initiated (PTL Freight Pipeline)": ("dealstage", "998351475"),
     "Agreement Signed (PTL Freight Pipeline)": ("dealstage", "998316459"),
     "Onboarding Completed (PTL Freight Pipeline)": ("dealstage", "998316458"),
     "Closed Lost (PTL Freight Pipeline)": ("dealstage", "998351476"),
     "RFI Sent (FTL Pipeline)": ("dealstage", "1032050961"),
     "Commercial Shared (FTL Pipeline)": ("dealstage", "1032050962"),
     "Commercial Negotiation (FTL Pipeline)": ("dealstage", "1032050963"),
     "Commercial Closed / Agreement Initiated (FTL Pipeline)": ("dealstage", "1032050964"),
     "Agreement Signed (FTL Pipeline)": ("dealstage", "1032050965"),
     "Onboarding Completed (FTL Pipeline)": ("dealstage", "1032050966"),
     "Closed Lost (FTL Pipeline)": ("dealstage", "1032050967"),
}


@app.route("/query", methods=["POST"])
def handle_query_direct(user_query):
    print(f"🛠️ Handling query: {user_query}")

    try:
        parsed = extract_query_info(user_query)
        print(f"📤 GPT extracted: {parsed}")

        intent = parsed.get("intent")
        deal_name = parsed.get("deal_name")
        owner_name = parsed.get("owner_name")
        filters = parsed.get("filters", [])
        date_range = parsed.get("date_range")

        filter_used = filters.copy()
        filters_dict = {}

        for f in filters:
            if not isinstance(f, dict):
                print(f"⚠️ Skipping invalid filter (not dict): {f}")
                continue

            for prop, val in f.items():
                if not prop or not val:
                    continue

                # ✅ Check if query mentions a deal stage (fuzzy)
                stage_key = val.lower().strip()
                if stage_key in stage_map:
                    stage_ids = stage_map[stage_key]
                    filters_dict["dealstage"] = {"operator": "IN", "value": stage_ids}
                    print(f"🔁 Stage '{val}' → dealstage IDs {stage_ids}")
                    continue

                # ✅ Regular nl_to_field_map
                if val in nl_to_field_map:
                    mapped_prop, mapped_val = nl_to_field_map[val]
                    filters_dict[mapped_prop] = {"operator": "EQ", "value": mapped_val}
                    print(f"🔁 Mapped '{val}' → ({mapped_prop}, {mapped_val})")

                elif prop == "hubspot_owner_id":
                    matched = next((v for k, v in OWNER_MAP.items() if k.lower() == val.lower()), None)
                    if not matched:
                        return {"error": f"Owner '{val}' not found in HubSpot"}, 400
                    filters_dict[prop] = {"operator": "EQ", "value": matched}
                    print(f"✅ Owner mapped: {val} → {matched}")

                else:
                    filters_dict[prop] = {"operator": "EQ", "value": val}

        if date_range:
            print(f"📅 Date range detected → from {date_range.get('from')} to {date_range.get('to')}")

        print(f"🔎 Searching deals with filters: {filters_dict} and date_range: {date_range}")

        # 🎯 Handle intents
        if intent == "list_deals":
            raw_deals = search_deals(filters=filters_dict, date_range=date_range)

            deals = []
            for deal in raw_deals:
                if isinstance(deal, str):
                    continue
                flat_deal = {**{k: v for k, v in deal.items() if k != 'properties'}, **deal.get("properties", {})}
                deals.append(flat_deal)

            return {
                "type": "deals",
                "deals": deals,
                "owner": owner_name,
                "filter": filter_used
            }, 200

        elif intent == "summarize_notes":
            if not deal_name:
                return {"error": "Missing deal_name for summarize_notes intent"}, 400
            deal = search_deal_by_name(deal_name)
            if not deal:
                return {"error": f"No deal named '{deal_name}' found"}, 404
            summary = summarize_notes(deal["id"])
            return {"type": "summary", "summary": summary}, 200

        elif intent == "performance_report":
            if not owner_name:
                return {"error": "Missing owner_name for performance report"}, 400

            owner_id = OWNER_MAP.get(owner_name)
            if not owner_id:
                return {"error": f"Owner '{owner_name}' not found"}, 404

            result = run_analysis_for_owner(owner_id)

            if result.get("status") == "no_deals":
                return {
                    "status": "no_deals",
                    "owner_name": owner_name,
                    "message": result.get("message")
                }, 200

            metrics = result.get("metrics", {})
            deals = result.get("deals", [])
            performance = result.get("performance_score")

            filtered_deals = [
                {
                    "deal_id": d.get("id"),
                    "deal_name": d.get("name"),
                    "owner_email": d.get("owner_email"),
                    "alerts": d.get("alerts"),
                    "last_note": d.get("last_note"),
                }
                for d in deals if d.get("alerts")
            ]

            return {
                "status": "success",
                "owner_name": owner_name,
                "owner_id": owner_id,
                "metrics": metrics,
                "deals": filtered_deals,
                "performance": performance
            }, 200

        else:
            return {"error": f"Unknown intent: {intent}"}, 400

    except Exception as e:
        print(f"❌ Error in handle_query_direct: {e}")
        return {"error": str(e)}, 500






