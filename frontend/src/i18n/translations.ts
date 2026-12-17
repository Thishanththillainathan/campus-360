export type LocaleCode = "en" | "ta" | "hi";

export interface TranslationPack {
  localeName: string;
  nav: {
    dashboard: string;
    passport: string;
    assess: string;
    gaps: string;
    roadmap: string;
    opportunities: string;
    planner: string;
    careers: string;
    taxonomy: string;
    projects: string;
    achievements: string;
    placement: string;
    teams: string;
    mentorship: string;
    ecosystem: string;
    governance: string;
    logout: string;
  };
  a11y: {
    title: string;
    subtitle: string;
    languageLabel: string;
    fontScaleLabel: string;
    highContrastLabel: string;
    reducedMotionLabel: string;
    savePrefs: string;
    savedNotice: string;
  };
  disclaimers: {
    deterministic: string;
    legalMedicalNote: string;
  };
}

export const TRANSLATIONS: Record<LocaleCode, TranslationPack> = {
  en: {
    localeName: "English",
    nav: {
      dashboard: "Dashboard",
      passport: "Passport",
      assess: "Assess",
      gaps: "Gaps",
      roadmap: "Roadmap",
      opportunities: "Opportunities",
      planner: "Planner",
      careers: "Careers",
      taxonomy: "Domains",
      projects: "Projects",
      achievements: "Achievements",
      placement: "Placement",
      teams: "Teams",
      mentorship: "Mentorship",
      ecosystem: "Ecosystem",
      governance: "Governance",
      logout: "Logout",
    },
    a11y: {
      title: "Language & Accessibility",
      subtitle: "Customize interface language, readable text scale, contrast, and motion.",
      languageLabel: "Interface Language",
      fontScaleLabel: "Text Scale",
      highContrastLabel: "High-contrast surfaces and borders",
      reducedMotionLabel: "Minimize UI animations and transitions",
      savePrefs: "Save Accessibility Preferences",
      savedNotice: "Preferences saved to your account.",
    },
    disclaimers: {
      deterministic:
        "Scores are calculated deterministically from documented evidence only—no AI guessing or employment guarantees.",
      legalMedicalNote:
        "Educational guidance only; official licensing and regulatory rules belong to each jurisdiction's statutory body.",
    },
  },
  ta: {
    localeName: "தமிழ் (Tamil)",
    nav: {
      dashboard: "முகப்பு",
      passport: "திறன் அடையாளம்",
      assess: "மதிப்பீடு",
      gaps: "இடைவெளி",
      roadmap: "வழிகாட்டி",
      opportunities: "வாய்ப்புகள்",
      planner: "திட்டமிடல்",
      careers: "தொழில்",
      taxonomy: "துறைகள்",
      projects: "திட்டங்கள்",
      achievements: "சாதனைகள்",
      placement: "வேலைவாய்ப்பு",
      teams: "குழுக்கள்",
      mentorship: "வழிகாட்டல்",
      ecosystem: "சமூகம்",
      governance: "அணுகல் & தரம்",
      logout: "வெளியேறு",
    },
    a11y: {
      title: "மொழி மற்றும் அணுகல் அமைப்புகள்",
      subtitle: "இடைமுக மொழி, எழுத்து அளவு, மாறுபாடு மற்றும் இயக்கத்தை தனிப்பயனாக்கவும்.",
      languageLabel: "இடைமுக மொழி",
      fontScaleLabel: "எழுத்து அளவு",
      highContrastLabel: "உயர்-மாறுபாடு (High contrast) மற்றும் எல்லைகள்",
      reducedMotionLabel: "அசைவு மற்றும் மாற்றங்களை குறைக்கவும்",
      savePrefs: "அமைப்புகளை சேமி",
      savedNotice: "அணுகல் அமைப்புகள் சேமிக்கப்பட்டன.",
    },
    disclaimers: {
      deterministic:
        "மதிப்பெண்கள் ஆவணப்படுத்தப்பட்ட சான்றுகளிலிருந்து மட்டுமே கணக்கிடப்படுகின்றன — AI மதிப்பீடு அல்லது வேலை உத்தரவாதம் இல்லை.",
      legalMedicalNote:
        "கல்வி வழிகாட்டுதல் மட்டுமே; அதிகாரப்பூர்வ உரிமம் மற்றும் சட்ட விதிகள் அந்தந்த ஒழுங்குமுறை அமைப்புகளுக்குரியவை.",
    },
  },
  hi: {
    localeName: "हिन्दी (Hindi)",
    nav: {
      dashboard: "डैशबोर्ड",
      passport: "स्किल पासपोर्ट",
      assess: "मूल्यांकन",
      gaps: "कौशल अंतर",
      roadmap: "रोडमैप",
      opportunities: "अवसर",
      planner: "योजनाकार",
      careers: "करियर",
      taxonomy: "क्षेत्र",
      projects: "प्रोजेक्ट्स",
      achievements: "उपलब्धियां",
      placement: "प्लेसमेंट",
      teams: "टीम",
      mentorship: "मेंटरशिप",
      ecosystem: "समुदाय",
      governance: "पहुँच और शासन",
      logout: "लॉगआउट",
    },
    a11y: {
      title: "भाषा और सुगम्यता (Accessibility)",
      subtitle: "इंटरफ़ेस भाषा, फ़ॉन्ट आकार, कॉन्ट्रास्ट और गति वरीयताएँ बदलें।",
      languageLabel: "इंटरफ़ेस भाषा",
      fontScaleLabel: "फ़ॉन्ट आकार",
      highContrastLabel: "उच्च कॉन्ट्रास्ट सतह और बॉर्डर",
      reducedMotionLabel: "एनीमेशन और ट्रांज़िशन कम करें",
      savePrefs: "पसंद सहेजें",
      savedNotice: "सुगम्यता प्राथमिकताएँ सहेजी गईं।",
    },
    disclaimers: {
      deterministic:
        "स्कोर केवल प्रमाणित साक्ष्य से निश्चित नियमों द्वारा निकाले जाते हैं — कोई AI अनुमान या नौकरी की गारंटी नहीं।",
      legalMedicalNote:
        "केवल शैक्षिक मार्गदर्शन; आधिकारिक लाइसेंसिंग और कानूनी नियम संबंधित नियामक संस्था द्वारा निर्धारित होते हैं।",
    },
  },
};
