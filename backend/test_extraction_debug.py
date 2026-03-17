# #!/usr/bin/env python3
# """
# Debug script to test extraction service with sample Serper data
# """
# import sys
# sys.path.insert(0, '/home/signity/Downloads/AI-Lead/backend')

# from app.services.company_extraction_service import company_extraction_service
# from app.services.ollama_service import ollama_service

# # Sample Serper result format
# test_results = [
#     {
#         "name": "Mayo Clinic",
#         "website": "https://www.mayoclinic.org",
#         "snippet": "Mayo Clinic is expanding its artificial intelligence and machine learning capabilities to improve patient care. The organization announced plans to hire 50+ AI specialists and is investing in new clinical decision support systems."
#     },
#     {
#         "name": "Cleveland Clinic",
#         "website": "https://www.clevelandclinic.org",
#         "snippet": "Cleveland Clinic announced a partnership with IBM to develop AI-powered diagnostic tools for radiology. The healthcare provider is also funding research into automated patient scheduling and medical records analysis."
#     },
#     {
#         "name": "Johns Hopkins Medicine",
#         "website": "https://www.hopkinsmedicine.org",
#         "snippet": "Johns Hopkins is investing in AI for clinical research automation. They recently opened a new innovation lab focused on healthcare AI and machine learning applications."
#     }
# ]

# print("=" * 80)
# print("EXTRACTION SERVICE DEBUG TEST")
# print("=" * 80)

# print("\n[TEST] Testing extraction service with 3 healthcare companies...")
# print(f"[TEST] Ollama service status: {ollama_service}")

# try:
#     results = company_extraction_service.extract_batch_from_search_results(
#         search_results=test_results,
#         industry="Healthcare"
#     )
    
#     print(f"\n[TEST] RESULT: Extracted {len(results)} companies")
    
#     for idx, company in enumerate(results, 1):
#         print(f"\n[TEST] Company {idx}:")
#         print(f"  Name: {company.get('company_name')}")
#         print(f"  Location: {company.get('location')}")
#         print(f"  AI Needs: {company.get('specific_ai_needs')}")
#         print(f"  Signals: {company.get('signals')}")
#         print(f"  Confidence: {company.get('confidence')}")
    
#     if len(results) == 0:
#         print("\n[ERROR] Extraction returned 0 results!")
#         print("[ERROR] This means either:")
#         print("  1. LLM is not responding correctly")
#         print("  2. JSON parsing is failing")
#         print("  3. Validation is too strict")
        
# except Exception as e:
#     print(f"\n[ERROR] Exception during extraction: {e}")
#     import traceback
#     traceback.print_exc()

# print("\n" + "=" * 80)
