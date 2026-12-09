import json, os
from google import genai
from .schemas import EventBrief, EventPlan

PROMPTS = {
 "Mastermind": "You are Mastermind, a strategic event planner. Create a realistic plan with objectives, assumptions, tasks, dependencies, schedule, budget and risks. Never claim bookings occurred. Return only JSON matching the EventPlan schema.",
 "Workhorse": "You are Workhorse, an operations specialist. Improve the supplied plan into an executable checklist, schedule and budget. Preserve constraints, estimate durations and assign owners. Return only JSON matching EventPlan.",
 "Devil's Advocate": "You are Devil's Advocate, an independent reviewer. Inspect budget, overlaps, dependencies, durations, missing tasks and risks. Return JSON with verdict approve/revise, issues and correction_requests. Do not approve to be agreeable."
}

def demo_plan(b: EventBrief) -> EventPlan:
    x=b.budget
    return EventPlan(event_summary=f"{b.event_type}: {b.event_name} for {b.guest_count} guests in {b.location}.", assumptions=["Supplier quotes and venue availability are unconfirmed.","Times are illustrative and require event-specific review."], objectives=["Deliver a coordinated guest experience","Stay within the approved budget"], tasks=[
      {"id":"t1","title":"Confirm venue and access","owner":"Event lead","duration_minutes":60,"start":"09:00","end":"10:00","priority":"critical"},
      {"id":"t2","title":"Confirm suppliers","owner":"Operations","duration_minutes":60,"start":"10:00","end":"11:00","depends_on":["t1"],"priority":"high"},
      {"id":"t3","title":"Finalize run of show","owner":"Program lead","duration_minutes":90,"start":"11:00","end":"12:30","depends_on":["t1"],"priority":"high"},
      {"id":"t4","title":"Readiness walkthrough","owner":"Event lead","duration_minutes":60,"start":"12:30","end":"13:30","depends_on":["t2","t3"],"priority":"critical"}], schedule=[
      {"id":"s1","title":"Venue setup","start":"09:00","end":"10:00","owner":"Operations"},{"id":"s2","title":"Supplier coordination","start":"10:00","end":"11:00","owner":"Operations"},{"id":"s3","title":"Program rehearsal","start":"11:00","end":"12:30","owner":"Program lead"},{"id":"s4","title":"Readiness walkthrough","start":"12:30","end":"13:30","owner":"Event lead"}], budget_items=[
      {"category":"Venue","item":"Venue and utilities","amount":round(x*.30,2)},{"category":"Catering","item":"Food and beverages","amount":round(x*.30,2)},{"category":"Production","item":"Audio visual and staging","amount":round(x*.15,2)},{"category":"People","item":"Staff and coordination","amount":round(x*.10,2)},{"category":"Contingency","item":"Reserve","amount":round(x*.15,2)}], risks=[
      {"id":"r1","title":"Supplier delay","severity":"high","likelihood":"medium","impact":"Late delivery may delay setup.","mitigation":"Confirm delivery windows and backup suppliers."},{"id":"r2","title":"Attendance variance","severity":"medium","likelihood":"medium","impact":"Guest changes affect seating and catering.","mitigation":"Set RSVP cutoff and retain capacity buffer."},{"id":"r3","title":"Technical failure","severity":"high","likelihood":"low","impact":"AV failure may interrupt the program.","mitigation":"Rehearse and prepare backup equipment."}], contingency_notes=["Keep a decision-maker available during setup.","Protect contingency funds until suppliers are confirmed."])

def call_json(client, role, payload):
    response=client.models.generate_content(model=os.getenv("GEMINI_MODEL","gemini-2.5-flash"), contents=PROMPTS[role]+"\nInput JSON:\n"+json.dumps(payload), config={"response_mime_type":"application/json"})
    return json.loads(response.text)

def create_plan(brief: EventBrief):
    key=os.getenv("GEMINI_API_KEY")
    if not key: return demo_plan(brief), "demo", {"verdict":"review","correction_requests":["Configure Gemini API key to enable live agent reasoning."]}
    client=genai.Client(api_key=key)
    plan=EventPlan.model_validate(call_json(client,"Mastermind",{"brief":brief.model_dump()}))
    plan=EventPlan.model_validate(call_json(client,"Workhorse",{"brief":brief.model_dump(),"plan":plan.model_dump()}))
    review=call_json(client,"Devil's Advocate",{"brief":brief.model_dump(),"plan":plan.model_dump()})
    return plan,"gemini",review
