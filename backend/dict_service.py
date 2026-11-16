import pandas as pd
import re

df = pd.read_csv('./backend/esco_skills_en.csv')

pref_set = set()
pref_original_map = {}
alt_to_pref_map = {}

for _, row in df.iterrows():
    pref = str(row['preferredLabel']).strip()
    if not pref or pref == 'nan':
        continue
        
    pref_lower = pref.lower()
    pref_set.add(pref_lower)
    pref_original_map[pref_lower] = pref
    
    alts = str(row.get('altLabels', ''))
    if pd.notna(alts) and alts != 'nan':
        for alt in alts.split('\n'):
            alt_clean = alt.strip().lower()
            if alt_clean:
                alt_to_pref_map[alt_clean] = pref

def clean_esco_label(label: str) -> str:
    if not label:
        return label
    return re.sub(r'\s*\([^)]*\)', '', label).strip()

def normalize_skill(candidate_skill):
    cand_lower = candidate_skill.strip().lower()
    
    if cand_lower in pref_set:
        return pref_original_map[cand_lower]

    if cand_lower in alt_to_pref_map:
        pref = clean_esco_label(alt_to_pref_map[cand_lower])
        # Agile → "ICT project management methodologies" Fix
        if len(pref.split()) >= 3 and len(candidate_skill.split()) <= 2:
            return candidate_skill
        return pref

    return candidate_skill

#print(normalize_skill("GIS"))