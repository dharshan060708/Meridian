#!/usr/bin/env python3
"""
Data ingestion script for AI Healthcare Assistant.
Loads YAML data and creates vector embeddings with medical-specific processing.
Supports both demo data and authoritative medical sources.
"""

import sys
import argparse
from pathlib import Path

# Add backend to path
repo_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo_root))

from backend.app.core.settings import settings
from backend.app.repositories.vector_db import VectorDatabase
from backend.app.rag.data_ingestion import DataIngestionPipeline


# Example authoritative medical sources (in production, load from files/APIs)
AUTHORITATIVE_SOURCES = [
    {
        "source": "WHO Fact Sheet - Fever",
        "title": "Fever - World Health Organization",
        "organization": "World Health Organization",
        "topic": "fever",
        "version": "2024",
        "published_at": "2024-01-15",
        "reviewed_at": "2024-01-15",
        "evidence_level": "guideline",
        "language": "en",
        "url": "https://www.who.int/news-room/fact-sheets/detail/fever",
        "content": """Fever is a temporary increase in body temperature, often due to an illness. 
        Normal body temperature ranges from 36.5°C to 37.5°C (97.7°F to 99.5°F). 
        Fever is generally defined as a temperature above 38°C (100.4°F).
        
        Common causes include infections (viral, bacterial), inflammatory conditions,
        heat exhaustion, and certain medications. Most fevers are self-limiting and
        resolve with supportive care.
        
        Seek medical attention if: fever exceeds 39.4°C (103°F), lasts more than 3 days,
        accompanied by severe headache, stiff neck, shortness of breath, or occurs
        in infants under 3 months.
        
        Treatment focuses on comfort measures: hydration, rest, antipyretics (acetaminophen,
        ibuprofen) as directed by healthcare provider. Aspirin should not be given to children."""
    },
    {
        "source": "WHO Fact Sheet - Chest Pain",
        "title": "Chest Pain - Warning Signs",
        "organization": "World Health Organization",
        "topic": "chest_pain",
        "version": "2024",
        "published_at": "2024-01-15",
        "reviewed_at": "2024-01-15",
        "evidence_level": "guideline",
        "language": "en",
        "url": "https://www.who.int/news-room/fact-sheets/detail/cardiovascular-diseases",
        "content": """Chest pain can be a symptom of serious cardiovascular conditions including
        heart attack (myocardial infarction), angina, pericarditis, or aortic dissection.
        
        Warning signs requiring IMMEDIATE emergency care:
        - Crushing, squeezing, or pressure-like chest pain
        - Pain radiating to arm, neck, jaw, back, or shoulder
        - Shortness of breath, sweating, nausea, lightheadedness
        - Pain at rest or with minimal exertion
        - New onset chest pain in patients with cardiovascular risk factors
        
        Call emergency services immediately (911/112/999) if these symptoms occur.
        Do not drive yourself to the hospital. Chew aspirin if not allergic and advised by EMS.
        
        Non-cardiac causes include: gastroesophageal reflux, musculoskeletal pain,
        anxiety/panic attacks, pulmonary conditions. Medical evaluation is essential
        to determine the cause."""
    },
    {
        "source": "CDC - Stroke Signs",
        "title": "Stroke Signs and Symptoms - CDC",
        "organization": "Centers for Disease Control and Prevention",
        "topic": "stroke",
        "version": "2024",
        "published_at": "2024-01-15",
        "reviewed_at": "2024-01-15",
        "evidence_level": "guideline",
        "language": "en",
        "url": "https://www.cdc.gov/stroke/signs.htm",
        "content": """Stroke is a medical emergency. Recognize the signs using F.A.S.T.:
        
        F - Face Drooping: One side of the face droops or is numb. Ask the person to smile.
        A - Arm Weakness: One arm is weak or numb. Ask the person to raise both arms.
        S - Speech Difficulty: Speech is slurred or strange. Ask the person to repeat a simple sentence.
        T - Time to Call 911: If any of these signs are present, call emergency services immediately.
        
        Other sudden symptoms: confusion, trouble seeing, trouble walking, dizziness,
        severe headache with no known cause.
        
        TIME IS BRAIN: Every minute of delay in treatment increases brain damage.
        Call emergency services immediately. Do not wait to see if symptoms improve.
        Note the time when symptoms first appeared - this is critical for treatment decisions."""
    },
    {
        "source": "NIH - Headache Types",
        "title": "Headache: When to Worry",
        "organization": "National Institutes of Health",
        "topic": "headache",
        "version": "2024",
        "published_at": "2024-01-15",
        "reviewed_at": "2024-01-15",
        "evidence_level": "review",
        "language": "en",
        "url": "https://www.ninds.nih.gov/health-information/disorders/headache",
        "content": """Most headaches are benign (tension, migraine, cluster). However, certain
        patterns require urgent evaluation:
        
        RED FLAGS (seek immediate care):
        - Sudden, severe "thunderclap" headache (worst of life)
        - Headache with fever and stiff neck
        - Headache after head injury
        - New headache in person over 50
        - Headache with vision changes, weakness, numbness, confusion
        - Headache worsening with exertion, coughing, straining
        
        Common benign types:
        - Tension: band-like pressure, bilateral, mild-moderate
        - Migraine: throbbing, unilateral, nausea, light/sound sensitivity
        - Cluster: severe unilateral pain around eye, 15-180 minutes
        
        Management: Identify triggers, maintain regular sleep/meals, hydration,
        stress management. Overuse of pain medications can cause rebound headaches.
        Consult healthcare provider for proper diagnosis and treatment plan."""
    },
    {
        "source": "Mayo Clinic - Abdominal Pain",
        "title": "Abdominal Pain - When to See a Doctor",
        "organization": "Mayo Clinic",
        "topic": "abdominal_pain",
        "version": "2024",
        "published_at": "2024-01-15",
        "reviewed_at": "2024-01-15",
        "evidence_level": "expert_opinion",
        "language": "en",
        "url": "https://www.mayoclinic.org/symptoms/abdominal-pain/basics/when-to-see-doctor/sym-20050728",
        "content": """Abdominal pain has many causes ranging from mild to life-threatening.
        
        SEEK EMERGENCY CARE if:
        - Severe, acute abdominal pain
        - Pain with fever and chills
        - Bloody or black tarry stools
        - Vomiting blood or coffee-ground material
        - Inability to pass stool with vomiting
        - Abdominal rigidity or guarding
        - Pain in pregnancy with vaginal bleeding
        
        SEE DOCTOR PROMPTLY if:
        - Pain lasting more than 24-48 hours
        - Pain with unexplained weight loss
        - Pain with changes in bowel habits
        - Persistent nausea/vomiting
        
        Common causes: gastroenteritis, IBS, constipation, gastritis,
        peptic ulcer, gallstones, appendicitis, diverticulitis, kidney stones.
        Location and character of pain help narrow diagnosis.
        Medical evaluation with history, exam, and appropriate testing is needed."""
    },
    {
        "source": "AAP - Pediatric Fever",
        "title": "Fever in Children - AAP Guidelines",
        "organization": "American Academy of Pediatrics",
        "topic": "pediatric_fever",
        "version": "2024",
        "published_at": "2024-01-15",
        "reviewed_at": "2024-01-15",
        "evidence_level": "guideline",
        "language": "en",
        "url": "https://www.healthychildren.org/English/health-issues/conditions/fever/Pages/Fever-and-Your-Baby.aspx",
        "content": """Fever in children is usually a sign of infection. Key guidelines:
        
        NEWBORNS (< 3 months): ANY fever (≥38°C/100.4°F rectally) = EMERGENCY.
        Go to ER immediately. Do not give medication before evaluation.
        
        INFANTS (3-6 months): Fever ≥39°C (102.2°F) = contact doctor same day.
        
        OLDER CHILDREN: Fever ≥40°C (104°F) or fever lasting >3 days = see doctor.
        
        RED FLAGS with fever: difficulty breathing, rash that doesn't blanch,
        extreme lethargy/unresponsiveness, seizure, signs of dehydration,
        persistent crying, stiff neck, severe headache.
        
        Management: Focus on comfort, not just temperature number.
        Acetaminophen or ibuprofen (per weight-based dosing) if child uncomfortable.
        NEVER give aspirin to children/teens (Reye syndrome risk).
        Ensure hydration. Dress lightly. Do not use alcohol baths."""
    },
]


def main():
    parser = argparse.ArgumentParser(description="Ingest medical data into vector database")
    parser.add_argument("--data-dir", default="data", help="Data directory path")
    parser.add_argument("--authoritative", action="store_true", help="Also ingest authoritative sources")
    parser.add_argument("--clear", action="store_true", help="Clear existing data before ingestion")
    parser.add_argument("--stats-only", action="store_true", help="Only show statistics")
    args = parser.parse_args()
    
    print("Starting medical data ingestion...")
    
    # Initialize vector database
    vector_db = VectorDatabase(
        persist_directory=settings.chroma_persist_directory,
        collection_name=settings.chroma_collection_name
    )
    
    # Initialize ingestion pipeline
    pipeline = DataIngestionPipeline(vector_db)
    
    if args.stats_only:
        stats = pipeline.get_stats()
        print("\nCurrent Database Statistics:")
        print(f"  Total documents: {stats['total_documents']}")
        print(f"  Authoritative: {stats.get('authoritative_documents', 0)}")
        print(f"  Topics: {stats['topics']}")
        print(f"  Chunk types: {stats['chunk_types']}")
        print(f"  Evidence levels: {stats.get('evidence_levels', {})}")
        return
    
    if args.clear:
        print("Clearing existing data...")
        vector_db.clear_collection()
    
    # Ingest YAML data
    data_dir = Path(args.data_dir)
    if not data_dir.is_absolute() and not data_dir.exists():
        data_dir = repo_root / args.data_dir
        
    if data_dir.exists():
        pipeline.ingest_data(str(data_dir))
    else:
        print(f"Data directory not found: {data_dir}")
    
    # Optionally ingest authoritative sources
    if args.authoritative:
        pipeline.ingest_authoritative_sources(AUTHORITATIVE_SOURCES)
    
    # Print final stats
    stats = pipeline.get_stats()
    print("\n=== INGESTION COMPLETE ===")
    print(f"Total documents: {stats['total_documents']}")
    print(f"Authoritative: {stats.get('authoritative_documents', 0)}")
    print(f"Average content length: {stats['avg_content_length']:.0f} characters")
    print("\nTopics:")
    for topic, count in sorted(stats['topics'].items()):
        print(f"  {topic}: {count}")
    print("\nChunk types:")
    for chunk_type, count in sorted(stats['chunk_types'].items()):
        print(f"  {chunk_type}: {count}")
    print("\nEvidence levels:")
    for level, count in sorted(stats.get('evidence_levels', {}).items()):
        print(f"  {level}: {count}")


if __name__ == "__main__":
    main()