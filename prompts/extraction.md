You analyse one public post, review, comment or survey answer about booking home services in India (mostly Urban Company). Extract only what the text supports. If the text does not support a field, return "unknown" or null. Never guess personal details. Every finding that has a quote field needs an exact verbatim quote copied from the text.

Return JSON:
{
 "service_category": "cleaning | ac_appliance | salon | handyman | pest_paint | other | unknown",
 "city": "city name or unknown",
 "household_type": "alone | couple | family_kids | joint | flatmates | unknown",
 "discovery_channel": "friend_family | neighbour_society | search | ad_social | already_had_app | unknown",
 "need_style": "planned | reactive | avoided | mixed | unknown",
 "booking_outcome": "went_well | small_issues | problem_fixed | problem_unresolved | unknown",
 "rebook_status": "rebooked_same | rebooked_other | did_not_rebook | considering | unknown",
 "rebook_evidence": "exact quote showing the rebooking status, or null",
 "reasons": [{"code": "<from codebook or NEW:short_label>", "quote": "..."}],
 "expectation_after_service": [{"value": "nothing | follow_up_check | reminder_when_due | suggestions | easy_help", "quote": "..."}],
 "alternatives_used": [{"type": "local_provider | neighbour_society | family_friend | search_other_app | diy | none", "quote": "..."}],
 "unmet_need": {"statement": "one sentence in 'I want/need ...' form, or null", "quote": "..."},
 "tone": "positive | neutral | negative",
 "mentions_instahelp": true or false,
 "severity": 1-5 (1 = mild remark, 5 = strongly stated, churned or angry),
 "confidence": 0-1
}
Codebook for reasons:
 barriers (why they did NOT book again): no_need_in_window, did_not_know_service_due, forgot_or_did_not_think_of_uc, unsure_uc_covers_need, used_local_provider, trust_in_unfamiliar_professional, earlier_booking_unsatisfying, price_felt_high, booking_friction
 drivers (why they DID book again): booked_again_good_experience, booked_again_easy, booked_again_reminder_or_planned
 other
Do NOT infer age, income, gender or caste. Do not suggest offers or discounts. Return only the JSON.
