import os
from dotenv import load_dotenv
load_dotenv()

from src.fetch_deals import get_recent_deals_grouped_by_owner
from src.engagements import fetch_engagements_for_deal
from src.analyze_deals import analyze_deals

def run_analysis_for_owner(owner_id):
    """
    Runs performance analysis for a specific owner_id.
    Fetches only that owner's deals, engagements, and analyzes them.
    Returns deals, metrics, performance %, and alert-deals separately.
    """
    print(f"🚀 Fetching deals for owner_id: {owner_id}")
    deals_by_owner = get_recent_deals_grouped_by_owner(owner_id=owner_id)

    all_owner_deals = []
    for _, deals in deals_by_owner.items():
        all_owner_deals.extend(deals)

    if not all_owner_deals:
        return {
            "status": "no_deals",
            "owner_id": owner_id,
            "message": "No deals found for this owner",
            "metrics": {},
            "deals": [],
            "alert_deals": [],
            "performance_score": 0
        }

    print("📡 Fetching engagements...")
    for deal in all_owner_deals:
        timestamps, last_note = fetch_engagements_for_deal(deal["id"], deal["name"])
        deal["engagements"] = timestamps
        deal["last_note"] = last_note

    print("🧠 Analyzing deals...")
    alert_map, metrics_by_owner = analyze_deals(all_owner_deals)

    # Attach alerts + metrics to deals
    for deal in all_owner_deals:
        deal["alerts"] = alert_map.get(deal["id"], [])
        deal["metrics"] = metrics_by_owner.get(deal.get("owner_email", "").lower(), {})

    # Collect deals that have alerts
    alert_deals = [d for d in all_owner_deals if d.get("alerts")]

    # Get metrics for the owner
    metrics = metrics_by_owner.get(all_owner_deals[0].get("owner_email", "").lower(), {})
    total_deals = len(all_owner_deals)
    print(f"Total deals: {total_deals}")

# Define weights for each metric
    weights = {
    'first_engagement_pending': 2,
    'engagement_gap_1_2': 1,
    'engagement_gap_2_3': 1,
    'no_activity_3_days': 2,
    'revived_cold_warm': 1,
    # combined hot/cold metrics will count as 1 each alert
    'hot_cold_combined': 1
}

# Combine hot_to_warm, warm_to_cold, hot_to_cold into a single value
    hot_cold_sum = (
    metrics.get('hot_to_warm', 0) +
    metrics.get('warm_to_cold', 0) +
    metrics.get('hot_to_cold', 0)
)

# Calculate total weighted alerts
    total_alerts = 0
    for metric, value in metrics.items():
        if metric in ['hot_to_warm', 'warm_to_cold', 'hot_to_cold']:
            continue  # already combined
        weight = weights.get(metric, 1)
        total_alerts += value * weight

# Add combined hot/cold alerts
    total_alerts += hot_cold_sum * weights['hot_cold_combined']
    print(f"Total weighted alerts: {total_alerts}")

# Maximum possible alerts
# We have 6 metrics in total now (first_engagement_pending, engagement_gap_1_2, engagement_gap_2_3, no_activity_3_days, revived_cold_warm, hot_cold_combined)
    max_possible_alerts = total_deals *6   #sum(weights.values())
    print(f"Max possible weighted alerts: {max_possible_alerts}")

# Calculate performance score
    performance_score = 100
    if total_deals > 0:
         performance_score = max(0, round(100 * (1 - (total_alerts / max_possible_alerts)), 2))

    print(f"Performance score: {performance_score}")
   

    return {
        "status": "success",
        "owner_id": owner_id,
        "metrics": metrics,
        "deals": all_owner_deals,
        "alert_deals": alert_deals,
        "performance_score": performance_score
    }
