import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Language = "en" | "ta";

const tamil: Record<string, string> = {
  "Collection": "தொகுப்பு", "Role": "பங்கு", "Editor": "பதிப்பாசிரியர்", "Reviewer": "மதிப்பாய்வாளர்",
  "Import OCR files": "OCR கோப்புகளைச் சேர்க்கவும்", "Reset demo": "செயல்விளக்கத்தை மீட்டமை", "Opening collection...": "தொகுப்பைத் திறக்கிறது...",
  "Notice:": "கவனம்:", "sources compared": "சான்றுகள் ஒப்பிடப்பட்டன", "reading difference": "வாசக வேறுபாடு", "reading differences": "வாசக வேறுபாடுகள்",
  "Whole passage comparison": "முழுக் குறள் ஒப்பீடு", "Detailed comparison": "விரிவான ஒப்பீடு", "Selected Witness": "தேர்ந்தெடுத்த சான்று",
  "Consensus": "ஒத்த வாசகம்", "All Sources in Complete Agreement": "அனைத்துச் சான்றுகளிலும் ஒரே வாசகம்",
  "No textual variations or condition annotations detected for this passage. The diplomatic transcriptions across all witnesses are identical.": "இந்தக் குறளில் வாசக வேறுபாடோ நிலைக் குறிப்போ இல்லை. எல்லாச் சான்றுகளிலும் அசல் எழுத்துப் பதிவுகள் ஒரே மாதிரி உள்ளன.",
  "No passage selected. Choose a passage from the navigation sidebar.": "குறள் தேர்ந்தெடுக்கப்படவில்லை. இடப்பக்கப் பட்டியலில் ஒன்றைத் தேர்ந்தெடுக்கவும்.",
  "Reset Workspace State": "பணிநிலையை மீட்டமை", "Close modal": "சாளரத்தை மூடு", "Cancel": "ரத்து செய்", "Resetting...": "மீட்டமைக்கிறது...", "Confirm Reset": "மீட்டமைப்பை உறுதிசெய்",
  "This will clear in-progress editorial drafts, peer approvals, coverage records, and generated export snapshots.": "இது நடைபெறும் பதிப்பாசிரியர் வரைவுகள், சக மதிப்பாய்வு ஒப்புதல்கள், முழுமைச் சோதனைகள், உருவாக்கப்பட்ட ஏற்றுமதிப் பதிவுகள் ஆகியவற்றை நீக்கும்.",
  "The source images, imported OCR, and other collections will remain.": "மூலப் படங்கள், சேர்க்கப்பட்ட OCR தரவு, மற்ற தொகுப்புகள் ஆகியவை மாறாது.",
  "in collection": "தொகுப்பில்", "sources": "சான்றுகள்", "Base witness": "அடிப்படைச் சான்று", "Comparison witness": "ஒப்பீட்டுச் சான்று",
  "manuscript": "ஓலைச்சுவடி", "printed edition": "அச்சுப் பதிப்பு", "commentary quote": "உரை மேற்கோள்",
  "Shelfmark:": "நூலகக் குறியீடு:", "Institution:": "நிறுவனம்:", "Year:": "ஆண்டு:", "Specialist checked": "நிபுணர் சரிபார்த்தது",
  "Transcription checked": "எழுத்துப் பதிவு சரிபார்த்தது", "Reference text": "ஒப்புநோக்கு வாசகம்", "Transcription unreviewed": "எழுத்துப் பதிவு மதிப்பாய்வு செய்யப்படவில்லை",
  "Annotations to review": "குறிப்புகள் மதிப்பாய்வில்", "Annotations checked": "குறிப்புகள் சரிபார்க்கப்பட்டன", "Revision": "திருத்தம்",
  "View source image": "மூலப் படத்தைப் பார்", "Inspect source image": "மூலப் படத்தை ஆய்வு செய்", "Citation only": "மேற்கோள் மட்டும்", "Edit text": "வாசகத்தைத் திருத்து",
  "Review annotations": "குறிப்புகளை மதிப்பாய்வு செய்", "Condition Annotations": "நிலைக் குறிப்புகள்", "Omitted in Source": "மூலத்தில் விடுபட்டது",
  "Source Not Available": "மூலம் கிடைக்கவில்லை", "Passage is missing or not preserved in this witness. Excluded from comparison.": "இந்தச் சான்றில் குறள் இல்லை அல்லது பாதுகாக்கப்படவில்லை. ஒப்பீட்டில் சேர்க்கப்படவில்லை.",
  "Rights:": "உரிமைகள்:", "Provenance:": "மூல வரலாறு:", "Original Tamil transcription": "அசல் தமிழ் எழுத்துப் பதிவு",
  "Ready to export": "ஏற்றுமதிக்குத் தயார்", "Review in progress": "மதிப்பாய்வு நடைபெறுகிறது", "decisions approved": "முடிவுகள் ஒப்புதல் பெற்றன",
  "awaiting review": "மதிப்பாய்வுக்குக் காத்திருக்கின்றன", "marked uncertain": "ஐயமாகக் குறிக்கப்பட்டன", "Review Queue": "மதிப்பாய்வுப் பட்டியல்",
  "Hide requirements": "தேவைகளை மறை", "View requirements": "தேவைகளைப் பார்", "Recording...": "பதிவாகிறது...", "Acknowledge Coverage": "முழுமையை உறுதிசெய்",
  "Coverage verified by": "முழுமையைச் சரிபார்த்தவர்", "Before export:": "ஏற்றுமதிக்கு முன்:",
  "Source image": "மூலப் படம்", "No source image is linked to this reading.": "இந்த வாசகத்துடன் மூலப் படம் இணைக்கப்படவில்லை.",
  "Reset": "மீட்டமை", "Show Full Image": "முழுப் படத்தைக் காட்டு", "Focus Region": "பகுதியை மையப்படுத்து", "Passage context": "குறளின் சூழல்",
  "Passage excerpt": "குறள் பகுதி", "Source image unavailable:": "மூலப் படம் கிடைக்கவில்லை:", "could not be loaded.": "ஏற்ற முடியவில்லை.",
  "Image record": "படப் பதிவு", "File:": "கோப்பு:", "Region:": "பகுதி:", "Image:": "படம்:",
  "Textual collation": "வாசக ஒப்பீடு", "Choose the reading": "வாசகத்தைத் தேர்ந்தெடு", "Compared readings": "ஒப்பிடப்பட்ட வாசகங்கள்",
  "Type of difference": "வேறுபாட்டின் வகை", "Reason for choice": "தேர்வுக்கான காரணம்", "Save revision": "திருத்தத்தைச் சேமி", "Save draft": "வரைவைச் சேமி",
  "Submit for Review": "மதிப்பாய்வுக்கு அனுப்பு", "Peer Reviewer Actions": "சக மதிப்பாய்வுச் செயல்கள்", "Active Actor:": "செயலில் இருப்பவர்:",
  "Approve Decision": "முடிவை ஒப்புக்கொள்", "Return for Revision": "திருத்தத்திற்கு அனுப்பு", "Latest review:": "கடைசி மதிப்பாய்வு:",
  "Approved": "ஒப்புதல் பெற்றது", "Returned": "திருப்பப்பட்டது", "by": "செய்தவர்", "Previous Unit": "முந்தைய பகுதி", "Next Unit": "அடுத்த பகுதி",
  "Unit": "பகுதி", "Reading": "வாசகம்", "of": "இல்", "View image": "படத்தைப் பார்", "unresolved": "தீர்மானிக்கப்படாதது",
  "Substantive Variant": "பொருள் வேறுபாடு", "Orthographic Variant": "எழுத்து வேறுபாடு", "Unclassified / Unresolved": "வகைப்படுத்தப்படாதது / தீர்மானிக்கப்படாதது",
  "Publication output": "பதிப்பு வெளியீடு", "Critical Edition & Apparatus": "செம்பதிப்பும் வாசக வேறுபாட்டுப் பட்டியலும்",
  "Approved Edition": "ஒப்புதல் பெற்ற பதிப்பு", "Provisional Draft": "தற்காலிக வரைவு", "Exporting...": "ஏற்றுமதி செய்கிறது...",
  "Reviewed": "மதிப்பாய்வு செய்யப்பட்டது", "Draft": "வரைவு", "Main Text": "முதன்மை வாசகம்", "Critical Apparatus": "வாசக வேறுபாட்டுப் பட்டியல்",
  "Units": "பகுதிகள்", "Accepted:": "ஏற்கப்பட்ட வாசகம்:", "Collapse": "சுருக்கு", "Rationale": "காரணம்", "Variants:": "மாற்று வாசகங்கள்:",
  "No other alternatives in this unit.": "இந்தப் பகுதியில் வேறு மாற்று வாசகம் இல்லை.", "Conditions:": "நிலைகள்:", "Unit ID:": "பகுதி எண்:", "Type:": "வகை:",
  "Classification:": "வகைப்படுத்தல்:", "Editorial Rationale:": "பதிப்பாசிரியர் காரணம்:", "Editor:": "பதிப்பாசிரியர்:", "Reviewer:": "மதிப்பாய்வாளர்:", "Reviewed:": "மதிப்பாய்வு:",
  "Kural 8 · Live OCR demonstration": "குறள் 8 · நேரடி OCR செயல்விளக்கம்", "Both files selected": "இரு கோப்புகளும் தேர்ந்தெடுக்கப்பட்டன",
  "Choose the two files together": "இரு கோப்புகளையும் ஒன்றாகத் தேர்ந்தெடு", "Browse": "கோப்புகளைத் தேடு", "Prepared demo files:": "தயாரான செயல்விளக்கக் கோப்புகள்:",
  "OCR result": "OCR வெளியீடு", "Evidence image": "சான்றுப் படம்", "Source record": "மூலப் பதிவு", "Files checked": "கோப்புகள் சரிபார்க்கப்பட்டன",
  "Ready to compare": "ஒப்பீட்டுக்குத் தயார்", "Raw OCR": "அசல் OCR", "Create comparison": "ஒப்பீட்டை உருவாக்கு", "Try again": "மீண்டும் முயல்க",
  "Reading files…": "கோப்புகளைப் படிக்கிறது…", "Creating…": "உருவாக்குகிறது…", "Close": "மூடு",
  "Correct Source Reading": "மூல வாசகத்தைத் திருத்து", "Corrected Diplomatic Transcription:": "திருத்திய அசல் எழுத்துப் பதிவு:",
  "Correction Explanation Note:": "திருத்தத்திற்கான விளக்கம்:", "Add Condition": "நிலைக் குறிப்பைச் சேர்", "Graphemes:": "எழுத்துக்கூறுகள்:",
  "Note": "குறிப்பு", "Saving...": "சேமிக்கிறது...", "Save Revision": "திருத்தத்தைச் சேமி", "Review Annotations": "குறிப்புகளை மதிப்பாய்வு செய்",
  "Witness Reading": "சான்று வாசகம்", "No text": "வாசகம் இல்லை", "Reviewer Verification Note:": "மதிப்பாய்வாளர் சரிபார்ப்புக் குறிப்பு:",
  "Confirming...": "உறுதிசெய்கிறது...", "Confirm Verification": "சரிபார்ப்பை உறுதிசெய்", "Editorial Review Queue — Submitted Decisions": "பதிப்பாசிரியர் மதிப்பாய்வுப் பட்டியல் — சமர்ப்பிக்கப்பட்ட முடிவுகள்",
  "Active Reviewer:": "செயலில் உள்ள மதிப்பாய்வாளர்:", "collation unit(s) awaiting review": "ஒப்பீட்டுப் பகுதிகள் மதிப்பாய்வுக்குக் காத்திருக்கின்றன",
  "SUBMITTED": "சமர்ப்பிக்கப்பட்டது", "Inspect in Editor": "பதிப்பாசிரியர் பகுதியில் ஆய்வு செய்", "Accepted Reading:": "ஏற்கப்பட்ட வாசகம்:",
  "Submitted by:": "சமர்ப்பித்தவர்:", "Peer Review Policy:": "சக மதிப்பாய்வு விதி:", "Approve": "ஒப்புக்கொள்", "Return": "திருப்பு",
  "open": "திறந்தது", "draft": "வரைவு", "submitted": "சமர்ப்பிக்கப்பட்டது", "approved": "ஒப்புதல் பெற்றது", "returned": "திருப்பப்பட்டது", "stale": "பழைய முடிவு",
  "unclear": "தெளிவில்லை", "damage": "சேதம்", "orthographic": "எழுத்து வேறுபாடு", "substantive": "பொருள் வேறுபாடு", "unclassified": "வகைப்படுத்தப்படாதது",
  "Match": "பொருத்தம்", "Substitution": "மாற்று வாசகம்", "Deletion": "விடுபாடு", "Insertion": "சேர்ப்பு", "fine_grained": "விரிவான ஒப்பீடு",
  "match": "பொருத்தம்", "substitution": "மாற்று வாசகம்", "deletion": "விடுபாடு", "insertion": "சேர்ப்பு",
  "Pending Decision": "முடிவு நிலுவையில்", "base_witness": "அடிப்படைச் சான்று", "human_decision": "மனிதர் தேர்வு",
  "CICT specimen licence CC BY 4.0; original image Zenodo 10.5281/zenodo.20793633 licence cc-by-4.0. Credit CICT as contributor/hosting institution; holding institution unknown. No endorsement.": "CICT மாதிரிக்கு CC BY 4.0 உரிமம்; அசல் படத்தின் Zenodo 10.5281/zenodo.20793633 உரிமமும் CC BY 4.0. பங்களிப்பாளர்/வழங்குநர் நிறுவனமாக CICT-ஐக் குறிப்பிடவும்; பாதுகாப்பு நிறுவனம் தெரியவில்லை. இதை CICT-இன் ஒப்புதலாகக் கருத வேண்டாம்.",
  "unknown; record CICT-PLM-GT-001 linked to Zenodo 20793633; not an independence claim": "மூல உறவு தெரியவில்லை; CICT-PLM-GT-001 பதிவு Zenodo 20793633-உடன் இணைக்கப்பட்டுள்ளது; தனித்த சான்று என்ற கூற்று அல்ல.",
  "Robarts - University of Toronto (scan contributor)": "ராபர்ட்ஸ் — டொராண்டோ பல்கலைக்கழகம் (படமாக்கிய பங்களிப்பாளர்)",
  "Wikimedia file description identifies public-domain original and mechanical scan (PD-scan; author died 1908). IA metadata NOT_IN_COPYRIGHT (US). New AI text extraction unreviewed; no Wikisource community transcription imported.": "விக்கிமீடியா விளக்கத்தின்படி அசலும் அதன் இயந்திரப் படப்பதிவும் பொது உரிமையில் உள்ளன (PD-scan; ஆசிரியர் 1908-இல் இறந்தார்). Internet Archive பதிவில் US-க்கு NOT_IN_COPYRIGHT என உள்ளது. புதிய AI வாசகப் பதிவு மதிப்பாய்வு செய்யப்படவில்லை; Wikisource சமூகப் பதிவு இறக்குமதி செய்யப்படவில்லை.",
  "Distinct printed edition, London: W.H. Allen & Co., 1886; relationship to the CICT manuscript unknown. Wikimedia copy and Internet Archive scan count as ONE source.": "லண்டனில் W.H. Allen & Co. வெளியிட்ட தனி அச்சுப் பதிப்பு (1886); CICT சுவடியுடனான உறவு தெரியவில்லை. விக்கிமீடியா நகலும் Internet Archive படமும் ஒரே மூலச் சான்றாகக் கணக்கிடப்படுகின்றன.",
  "CICT transcription label L3; broad context, not certified segmentation": "CICT எழுத்துப் பதிவு குறி L3; விரிவான சூழல், உறுதிசெய்யப்பட்ட பகுப்பல்ல",
  "CICT transcription label L4; broad context, not certified segmentation": "CICT எழுத்துப் பதிவு குறி L4; விரிவான சூழல், உறுதிசெய்யப்பட்ட பகுப்பல்ல",
  "CICT transcription label L5; broad context, not certified segmentation": "CICT எழுத்துப் பதிவு குறி L5; விரிவான சூழல், உறுதிசெய்யப்பட்ட பகுப்பல்ல",
  "CICT transcription label L7; broad context, not certified segmentation": "CICT எழுத்துப் பதிவு குறி L7; விரிவான சூழல், உறுதிசெய்யப்பட்ட பகுப்பல்ல",
  "CICT transcription label L8; broad context, not certified segmentation": "CICT எழுத்துப் பதிவு குறி L8; விரிவான சூழல், உறுதிசெய்யப்பட்ட பகுப்பல்ல",
  "OCR transcription attempt from the uploaded image; distinct from the CICT manuscript witness.": "பதிவேற்றப்பட்ட படத்திலிருந்து பெறப்பட்ட OCR எழுத்துப் பதிவு; CICT சுவடிச் சான்றிலிருந்து வேறுபட்டது.",
  "Public-domain mechanical scan per Wikimedia PD-scan / Public Domain Mark 1.0; Internet Archive metadata states NOT_IN_COPYRIGHT in the US.": "விக்கிமீடியாவின் PD-scan / Public Domain Mark 1.0 படி பொது உரிமைப் படப்பதிவு; Internet Archive பதிவின்படி அமெரிக்காவில் NOT_IN_COPYRIGHT.",
};

type I18n = { language: Language; setLanguage: (language: Language) => void; tr: (text: string) => string };
const Context = createContext<I18n>({ language: "ta", setLanguage: () => {}, tr: (text) => tamil[text] || text });

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>(() => {
    try { return localStorage.getItem("sempathippu-language") === "en" ? "en" : "ta"; }
    catch { return "ta"; }
  });
  useEffect(() => {
    document.documentElement.lang = language;
    document.title = language === "ta" ? "செம்பதிப்பு — பதிப்பாசிரியர் பணிமனை" : "SEMPATHIPPU — Editorial Workbench";
    try { localStorage.setItem("sempathippu-language", language); } catch { /* storage may be disabled */ }
  }, [language]);
  return <Context.Provider value={{ language, setLanguage, tr: (text) => language === "ta" ? tamil[text] || text : text }}>{children}</Context.Provider>;
}

export const useLanguage = () => useContext(Context);

export function witnessName(label: string, witnessId: string, language: Language): string {
  if (language === "en") return label;
  if (/CICT|GT-001/i.test(witnessId + label)) return "CICT GT-001 ஓலைச்சுவடி";
  if (/Pope/i.test(label + witnessId)) return label.includes("OCR") ? "ஜி. யூ. போப் · 1886 அச்சுப் பதிப்பு (OCR)" : "ஜி. யூ. போப் · 1886 அச்சுப் பதிப்பு";
  return label;
}

export function projectName(title: string, language: Language): string {
  if (language === "en") return title;
  if (/Tirukkural.*CICT.*Pope/i.test(title)) return "திருக்குறள் — CICT சுவடி மற்றும் போப் 1886 ஒப்பீடு";
  if (/OCR/i.test(title)) return title.replace(/Tirukkural|Kural/g, "குறள்").replace(/evidence comparison/gi, "சான்று ஒப்பீடு").replace(/G\. U\. Pope · 1886 printed edition/, "ஜி. யூ. போப் · 1886 அச்சுப் பதிப்பு");
  return title;
}

export function passageName(number: string, language: Language): string {
  return language === "ta" ? `குறள் ${number}` : `Kural ${number}`;
}

export function displayReadingText(value: string, language: Language): string {
  if (language === "en") return value
    .replace(/\[ஐயப்பாடு \/ UNRESOLVED\]/g, "[Unresolved]")
    .replace(/\[முடிவு செய்யப்படவில்லை \/ PENDING DECISION\]/g, "[Pending decision]")
    .replace(/\[விடுபட்டது \/ Deletion\]/g, "[Omitted]");
  return value
    .replace(/\[ஐயப்பாடு \/ UNRESOLVED\]/g, "[ஐயப்பாடு]")
    .replace(/\[முடிவு செய்யப்படவில்லை \/ PENDING DECISION\]/g, "[முடிவு நிலுவையில்]")
    .replace(/\[விடுபட்டது \/ Deletion\]/g, "[விடுபட்டது]");
}

export function displayCandidateLabel(label: string, witnessId: string, language: Language): string {
  if (/Explicit Uncertainty|UNRESOLVED/i.test(label)) return language === "ta" ? "வெளிப்படையான ஐயப்பாடு" : "Explicit uncertainty";
  return witnessName(label, witnessId, language);
}

export function localizeBlocker(value: string, language: Language): string {
  if (language === "en") return value;
  const ocr = value.match(/^Unreviewed OCR draft on (\d+) reading\(s\)\. Check the transcription against its source image before reviewed export\.$/);
  if (ocr) return `${ocr[1]} வாசகத்தில் மதிப்பாய்வு செய்யப்படாத OCR வரைவு உள்ளது. சரிபார்க்கப்பட்ட ஏற்றுமதிக்கு முன் அதன் மூலப் படத்துடன் எழுத்துப் பதிவை ஒப்பிடவும்.`;
  const units = value.match(/^(\d+) review unit\(s\) unapproved \(open: (\d+), draft: (\d+), submitted: (\d+), returned: (\d+), stale: (\d+)\)$/);
  if (units) return `${units[1]} ஒப்பீட்டுப் பகுதிகள் ஒப்புதல் பெறவில்லை (திறந்தவை: ${units[2]}, வரைவுகள்: ${units[3]}, சமர்ப்பிக்கப்பட்டவை: ${units[4]}, திருப்பப்பட்டவை: ${units[5]}, பழையவை: ${units[6]})`;
  if (value === "Passage coverage review missing. Reviewer must inspect and acknowledge full passage coverage.") return "குறளின் முழுமை மதிப்பாய்வு செய்யப்படவில்லை. மதிப்பாய்வாளர் முழுக் குறளையும் ஆய்வு செய்து உறுதிசெய்ய வேண்டும்.";
  return value;
}
