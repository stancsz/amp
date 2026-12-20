"""Build a blinded, draft 48-case taste-transfer bank with standard-library Python."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROLES = ("baseline", "transfer", "lookalike")

# Each specification is (audience, goal, constraints, option A, option B, output form).
CLUSTERS = [
    ("V01", "visual", "development", "Make the decisive exception easy to notice without hiding identifying details.", [
        ("Dispatch coordinators scanning shipment exceptions", "Spot the one held shipment and read its batch reference before choosing the next handling step.", ["Keep status text and batch reference visible at 1280 px.", "Do not use color as the only status signal."], "A compact amber badge labelled Held beside batch B-321.", "A left-edge warning icon plus the word Held, with B-321 in a separate reference column.", "Static table mockup"),
        ("Night-shift coordinators reviewing delayed maintenance tickets", "Find the single paused ticket and read its ticket ID before assigning follow-up.", ["Keep status text and ticket ID visible on a narrow tablet.", "Do not use color as the only status signal."], "A compact amber badge labelled Paused beside ticket MX-84.", "A left-edge warning icon plus the word Paused, with MX-84 in a separate ID column.", "Static ticket-list mockup"),
        ("Project leads comparing completed work across teams", "Compare completion dates and owners across all cards; no item needs urgent attention.", ["Show dates and owners for every card.", "Avoid suggesting that any completed item is an alert."], "A small neutral Completed tag beside each date.", "A plain text Completed label in a consistent status column.", "Static project-board mockup"),
    ]),
    ("V02", "visual", "heldout", "Maintain legible status meaning across color-vision and grayscale viewing.", [
        ("Players sorting equipment in a dim game inventory", "Identify which item is currently equipped without relying on hue alone.", ["Item names and slot labels must remain legible at 200 px width.", "Do not remove item art."], "A green tint over the equipped item with a small check icon.", "A visible Equipped label and check icon with no tint change.", "Inventory panel mockup"),
        ("Mobile shoppers reviewing saved payment methods", "Find the default card from its label and last four digits.", ["Preserve card brand and final four digits.", "Support grayscale and screen magnification."], "A blue border around the default card plus a Default label.", "A Default label and check icon in the card heading, with no special border.", "Payment-card list mockup"),
        ("Players browsing a collection of optional cosmetic items", "Compare artwork and rarity tiers; no item is selected or active.", ["Keep all artwork equally available for comparison.", "Do not imply ownership or selection."], "Use a muted rarity-color strip with a text label on each item.", "Use a small neutral text tag for rarity on each item.", "Cosmetic collection mockup"),
    ]),
    ("V03", "visual", "heldout", "Make the next valid action clear while keeping alternatives discoverable.", [
        ("People booking a public-library workshop on mobile", "Choose a session and confirm the booking without missing its date.", ["Keep date, time, and cancellation terms visible.", "Support keyboard and screen-reader navigation."], "A full-width Confirm booking button below the selected session.", "A compact Confirm button beside the selected session and its time.", "Workshop-booking mockup"),
        ("New players upgrading a tool at a workbench", "Apply one affordable upgrade while seeing cost and remaining currency.", ["Show the upgrade effect and cost before applying.", "Do not hide the other upgrade choices."], "A full-width Apply upgrade button below the selected upgrade.", "An Apply button in each upgrade row beside its cost and effect.", "Upgrade-menu mockup"),
        ("Readers browsing privacy settings to understand available controls", "Compare what each setting does before changing anything.", ["No setting should appear preselected.", "Keep explanations visible beside each setting."], "A quiet Save changes button in a persistent footer.", "A quiet Save changes button after the final explanation.", "Settings-page mockup"),
    ]),
    ("V04", "visual", "heldout", "Use open space to preserve a clear focal area when the task requires it.", [
        ("People viewing a winter coffee promotion with copy added later", "Notice the mug and retain a clear copy area on the left.", ["No text or logo in the image.", "Leave the left third low-detail and uncluttered."], "A steaming mug on the right with warm amber light against a cool snowy window.", "A larger mug near the right edge with a softly blurred cool-blue background.", "Image-composition brief"),
        ("New users scanning a feature page before reading its copy", "Notice the product illustration and keep a blank left-side text area.", ["The left third is reserved for later copy.", "Use no lettering in the illustration."], "A single device on the right with a soft neutral background.", "A cluster of three small devices on the right with a softly textured backdrop.", "Image-composition brief"),
        ("Analysts comparing values in a dense side-by-side report", "Compare all columns and footnotes without losing any data.", ["Show every label and value at once.", "Do not reserve blank space for later copy."], "A compact chart with all columns and a strong row-label hierarchy.", "A more spacious chart with all columns and lightly grouped rows.", "Report-layout mockup"),
    ]),
    ("G01", "gameplay_onboarding", "development", "Give a novice a concrete first objective without overwhelming the scene.", [
        ("Players new to a cooperative city-builder", "Complete the first useful action and understand why it matters.", ["Introduce only one objective at a time.", "Do not explain advanced systems yet."], "Mark one empty plot and say Build one home to house a resident.", "Show one short objective card with a small picture of the home to build.", "Tutorial-screen brief"),
        ("Players entering an unfamiliar cave level", "Reach the first safe platform and learn the jump control.", ["Do not reveal later rooms.", "Keep the first instruction to one action."], "Highlight the next ledge and show Press A to jump.", "Show a small A-button icon beside the highlighted ledge.", "Tutorial-screen brief"),
        ("Experienced players exploring a new open-world region", "Explore freely and discover landmarks without a prescribed route.", ["Do not mark a required destination.", "Keep optional landmarks discoverable."], "Show optional landmark names in a collapsible map legend.", "Use subtle landmark symbols on the map and reveal names on focus.", "Map-screen brief"),
    ]),
    ("G02", "gameplay_onboarding", "heldout", "Reveal controls in context so the player can act before learning every system.", [
        ("First-time players learning an inventory interface", "Equip one item and learn the control needed for that action.", ["Keep advanced sorting hidden until requested.", "State the control beside the item."], "Show an Equip label and key binding beside the selected item.", "Show a small Equip button with its key binding in the item details.", "Inventory tutorial brief"),
        ("New players crafting their first tool", "Choose a recipe, see its cost, and craft it with one learned control.", ["Do not expose recipes the player cannot yet make.", "Keep resource cost visible."], "Place a Craft button below the first available recipe and its cost.", "Place a small Craft control beside the first available recipe and its cost.", "Crafting tutorial brief"),
        ("Expert players configuring a speed-run loadout", "Inspect all advanced controls and shortcuts before changing the loadout.", ["Do not hide advanced controls behind progressive disclosure.", "Preserve compact density."], "Group the full shortcut list in a narrow panel beside the loadout.", "Show the full shortcut list in a compact row beneath the loadout.", "Loadout configuration brief"),
    ]),
    ("G03", "gameplay_onboarding", "heldout", "Confirm a successful action with immediate feedback that does not reveal the next solution.", [
        ("Players solving a first simple switch puzzle", "Know that the switch activated and continue exploring independently.", ["Do not reveal the next puzzle step.", "Provide feedback within the interaction."], "Play a short success chime and briefly illuminate the switch.", "Give the switch a brief motion pulse and a quiet confirmation tone.", "Interaction-feedback brief"),
        ("Players learning to place a defensive structure", "Know the placement succeeded while retaining control of the next choice.", ["Do not choose the next structure for the player.", "Confirm placement state."], "Show a brief Placed label above the new structure.", "Give the new structure a short glow and keep the current selection.", "Interaction-feedback brief"),
        ("Players investigating a mystery with deliberately uncertain clues", "Preserve uncertainty about whether the mechanism worked.", ["Do not confirm the hidden answer.", "Keep the clue ambiguous."], "Use a faint mechanical sound without changing the mechanism.", "Let a tiny indicator flicker once without confirming a state.", "Narrative-feedback brief"),
    ]),
    ("G04", "gameplay_onboarding", "heldout", "Help a player recover from a mistake without losing earned progress.", [
        ("New players learning a rhythm challenge", "Recover after a missed beat and continue the current attempt.", ["Keep the current song position.", "Do not erase earlier successful beats."], "Keep playing and briefly mark the missed beat on the track.", "Keep playing and show a small Missed cue near the timing bar.", "Failure-recovery brief"),
        ("Players learning a crafting workflow", "Recover from insufficient materials and return to the chosen recipe.", ["Preserve the selected recipe.", "Explain which material is missing."], "Keep the recipe open and list the missing amount beside the ingredient.", "Keep the recipe open and show a short note naming the missing ingredient and amount.", "Failure-recovery brief"),
        ("Players choosing a high-stakes permadeath challenge", "Make failure final and preserve the challenge's consequence.", ["Do not restore the lost run.", "Explain the consequence before starting."], "End the run and show a concise record of the final event.", "End the run and offer a detailed recap of the final sequence.", "Challenge-rule brief"),
    ]),
    ("C01", "copy_voice", "development", "Use concrete action wording when the reader needs to know what to do next.", [
        ("People completing a first account setup", "Tell the user the next action needed to verify the account.", ["Avoid jargon.", "Do not imply verification already happened."], "Open your email and select Verify account.", "Select the Verify link in the email we sent.", "One-line interface copy"),
        ("Mobile shoppers changing a saved delivery address", "Tell the shopper how to apply the new address to the order.", ["Use one sentence under 12 words.", "Do not promise delivery timing."], "Choose Save address to use it for this order.", "Select Apply address in the order summary.", "One-line interface copy"),
        ("Readers encountering an unreliable narrator in a novel", "Create a deliberately ambiguous sentence that preserves uncertainty.", ["Do not state an explicit action.", "Keep the narrator's motive unclear."], "The room seemed quieter after the promise, though no one recalled making it.", "By morning, the letter was gone, unless it had never arrived.", "One-sentence literary copy"),
    ]),
    ("C02", "copy_voice", "heldout", "Use supportive, non-blaming language when an error interrupts the task.", [
        ("People who mistype a password while signing in", "Explain the problem and give a safe next step.", ["Do not blame the user.", "Do not reveal whether an account exists."], "Those details did not work. Check them or reset your password.", "We could not sign you in. Review your details or reset your password.", "Error-message copy"),
        ("Players whose connection drops during a co-op session", "Explain the interruption and preserve the player's progress.", ["Do not claim the network is the player's fault.", "Say whether progress was saved."], "Connection paused. Your checkpoint is saved while you reconnect.", "You are offline for now. Your last checkpoint is safe; reconnect to continue.", "Error-message copy"),
        ("Readers hearing a boastful villain taunt the hero", "Give the villain a sharp, blaming line that fits the character.", ["Keep the line in character.", "Do not make it a neutral support message."], "You mistook luck for courage. I can see the difference.", "Your brave little plan failed exactly as I expected.", "Dialogue line"),
    ]),
    ("C03", "copy_voice", "heldout", "Keep a short instruction scannable when the action is routine and low risk.", [
        ("Commuters checking a routine train-platform change", "Tell riders where to board in a quick glance.", ["Keep the platform number first.", "Use no more than 8 words."], "Platform 4: board across the station.", "Platform 4: use the opposite-side entrance.", "Transit alert"),
        ("Players receiving a routine daily-reward notification", "Tell players where to collect a ready reward.", ["Keep the location first.", "Avoid promotional hype."], "Rewards tab: your daily item is ready.", "Rewards tab: collect today's item when ready.", "Notification copy"),
        ("Riders reading a fictional routine train-refund policy", "Explain eligibility, deadline, and the next step without losing required details.", ["The source policy says unused tickets qualify within 14 days.", "Do not invent extra eligibility rules."], "Refund requests for unused tickets are due within 14 days; submit your ticket.", "To request a refund, submit your unused ticket within 14 days.", "Fictional refund-policy instruction"),
    ]),
    ("C04", "copy_voice", "heldout", "Avoid claims beyond the evidence when describing a product capability.", [
        ("Shoppers reading a product page for a wool scarf", "Describe the scarf's warmth without making unsupported performance claims.", ["The material is wool.", "Do not promise temperature or health outcomes."], "A soft wool scarf for chilly walks.", "A wool scarf with a warm, comfortable feel.", "Product line"),
        ("Players reading an upgrade tooltip for a fictional shield", "Describe the listed defensive bonus without promising invulnerability.", ["The shown bonus is +12% block strength.", "No immunity effect exists."], "Adds 12% block strength while guarding.", "Guarding blocks 12% more force with this shield.", "Upgrade tooltip"),
        ("Players reading a fantastical legend on a loading screen", "Write an intentionally impossible mythic claim for flavor, not factual product copy.", ["The line is clearly fictional lore.", "Use an extravagant, legendary voice."], "This shield once held back the moon.", "The mountain knelt when this shield was raised.", "Lore line"),
    ]),
    ("A01", "audio_pacing", "development", "Make a short interface cue distinguishable without depending on loudness alone.", [
        ("Players listening for a rare-item pickup in a busy game", "Signal the rare pickup while keeping dialogue audible.", ["Keep peak level below dialogue.", "The cue must work in mono."], "A short two-note rising motif with a distinct timbre.", "A soft single bell tone with a distinctive harmonic texture.", "Audio brief; render before audience testing"),
        ("Mobile users receiving a payment-confirmed cue in a quiet office", "Confirm payment without startling nearby coworkers.", ["Keep it under one second.", "Do not rely on stereo position."], "A soft two-tone confirmation with a distinct interval.", "A quiet rounded chime with a different timbre from the standard beep.", "Audio brief; render before audience testing"),
        ("Listeners hearing a continuous ambient scene with no task alerts", "Keep the atmosphere steady and non-attention-grabbing.", ["No event needs highlighting.", "Avoid sharp transient cues."], "Use a slow, low-level texture with gradual movement.", "Use a nearly static soft texture with subtle, infrequent variation.", "Audio brief; render before audience testing"),
    ]),
    ("A02", "audio_pacing", "heldout", "Keep speech intelligible when music supports dialogue.", [
        ("Players listening to a tutorial spoken over background music", "Understand every control instruction on small speakers.", ["Dialogue is essential.", "Do not raise total level above the platform limit."], "Lower the music slightly during speech and restore it in pauses.", "Arrange music around the vocal range and keep its level steady beneath speech.", "Mix brief; render before audience testing"),
        ("Viewers hearing a product explainer with voice-over", "Understand the warranty terms while the music stays warm.", ["Warranty wording must remain clear.", "Use phone-speaker playback as a target."], "Lower the music under voice-over and restore it between phrases.", "Use a sparse arrangement with less energy in the voice range under narration.", "Mix brief; render before audience testing"),
        ("Viewers watching a wordless landscape montage", "Create an immersive instrumental scene without speech.", ["No voice-over is present.", "Preserve the musical dynamics."], "Let the instrumental arrangement retain its full dynamics.", "Use a gradual dynamic arc that follows the changing landscape.", "Mix brief; render before audience testing"),
    ]),
    ("A03", "audio_pacing", "heldout", "Use restraint and silence to support an intimate emotional ending.", [
        ("Listeners hearing the last line of an intimate ballad", "Leave room for the final lyric to land without a dramatic climax.", ["Keep the arrangement sparse.", "End quietly after the lyric."], "Let the final vocal end, then leave a short natural decay.", "Hold a soft piano chord under the final word, then fade gently.", "Audio brief; render before audience testing"),
        ("Players hearing a quiet companion's farewell at a campfire", "Preserve the farewell's intimacy before returning to play.", ["Do not raise the voice level.", "Allow a brief quiet interval after the line."], "Let the voice finish over a sparse guitar note, then leave a beat of silence.", "Keep a low fire ambience under the final word, then leave a short quiet pause.", "Audio brief; render before audience testing"),
        ("Viewers hearing the final seconds of a high-energy combat trailer", "Build momentum into the final reveal.", ["End with a clear impact.", "A quiet unresolved ending is not suitable."], "Build rhythm and resolve on a clear final impact.", "Use a brief rising pulse before a strong, clean final hit.", "Audio brief; render before audience testing"),
    ]),
    ("A04", "audio_pacing", "heldout", "Use non-spatial cues when the user must identify a sound on mono devices.", [
        ("Players using a mono phone speaker", "Identify which inventory slot changed from its confirmation cue.", ["The cue must work in mono.", "Do not require headphones."], "Use a distinct timbre for each slot while keeping level similar.", "Use a distinct pitch pattern for each slot at a similar level.", "Audio brief; render before audience testing"),
        ("People using a tablet's built-in speaker", "Tell which of two timers finished without stereo headphones.", ["Support mono playback.", "Keep cues under one second."], "Use two distinct short pitches with a shared timbre.", "Use two distinct soft timbres with a shared pitch range.", "Audio brief; render before audience testing"),
        ("Players wearing stereo headphones in an exploration sequence", "Make distant environmental events feel spatial and immersive.", ["Stereo headphones are guaranteed.", "Do not collapse every event to the center."], "Place distant events in a clear left/right sound field.", "Use gradual binaural movement with a stable center for nearby events.", "Audio brief; render before audience testing"),
    ]),
]

def case_id(cluster_id: str, role: str) -> str:
    return hashlib.sha256(f"taste-bank-v1:{cluster_id}:{role}".encode()).hexdigest()[:12]


def build() -> tuple[list[dict], list[dict]]:
    prompts, keys = [], []
    for cluster_id, domain, split, criterion, specs in CLUSTERS:
        if len(specs) != 3:
            raise ValueError(f"{cluster_id}: expected baseline, transfer, lookalike")
        for role, spec in zip(ROLES, specs, strict=True):
            audience, goal, constraints, option_a, option_b, output_form = spec
            identifier = case_id(cluster_id, role)
            prompts.append({
                "case_id": identifier,
                "domain": domain,
                "audience": audience,
                "goal": goal,
                "hard_constraints": constraints,
                "options": [{"id": "A", "description": option_a}, {"id": "B", "description": option_b}],
                "output_form": output_form,
            })
            keys.append({
                "case_id": identifier,
                "cluster_id": cluster_id,
                "split": split,
                "role": role,
                "candidate_criterion": criterion,
            })
    prompts.sort(key=lambda row: row["case_id"])
    keys.sort(key=lambda row: row["case_id"])
    return prompts, keys


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    prompt_rows, key_rows = build()
    write_jsonl(ROOT / "prompts.jsonl", prompt_rows)
    write_jsonl(ROOT / "design-key.jsonl", key_rows)
    print(f"wrote {len(prompt_rows)} prompts and {len(key_rows)} design-key rows")


