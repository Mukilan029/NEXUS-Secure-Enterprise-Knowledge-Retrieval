# -*- coding: utf-8 -*-
"""
NEXUS Enterprise Security & RAG Test Suite
Covers:
- Text extraction and chunking across document formats
- Server-side RBAC and privilege escalation defenses
- Document-level security access control
- API endpoint validation and error handling
- Audit logging verification
"""

import os
import sys
import json
import unittest

# Ensure backend directory is in sys.path
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Set mock mode for isolated unit testing
os.environ["MOCK_AI_MODE"] = "true"

from app import app, get_verified_role, load_users, load_doc_metadata, save_doc_metadata
from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


class TestDocumentIngestion(unittest.TestCase):
    """Verifies text extraction and chunking pipeline."""

    def test_docx_extraction(self):
        docx_path = os.path.join(backend_dir, "documents", "EAD_Module_4.docx")
        if os.path.exists(docx_path):
            loader = Docx2txtLoader(docx_path)
            docs = loader.load()
            self.assertGreater(len(docs), 0, "DOCX should yield at least one document.")
            self.assertGreater(len(docs[0].page_content), 100, "DOCX should have non-trivial text content.")
            print(f"  [PASS] DOCX Extraction: {len(docs[0].page_content)} characters extracted.")
        else:
            self.skipTest(f"Sample DOCX file not found at {docx_path}")

    def test_pdf_extraction(self):
        pdf_path = os.path.join(backend_dir, "..", "documents", "TEst.pdf")
        if os.path.exists(pdf_path):
            loader = PyPDFLoader(pdf_path)
            docs = loader.load()
            self.assertGreater(len(docs), 0, "PDF should yield pages.")
            self.assertIn("page", docs[0].metadata, "PDF page metadata should be present.")
            print(f"  [PASS] PDF Extraction: {len(docs)} pages loaded.")
        else:
            self.skipTest(f"Sample PDF file not found at {pdf_path}")

    def test_chunking_and_metadata_preservation(self):
        from langchain_core.documents import Document
        sample_text = (
            "NEXUS Secure Retrieval System. " * 50 +
            "\n\nConfidential Financial Appendix. " * 30
        )
        sample_doc = Document(
            page_content=sample_text,
            metadata={"source": "confidential_plan.docx", "role": "manager", "page": 1}
        )

        splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
        chunks = splitter.split_documents([sample_doc])

        self.assertGreater(len(chunks), 1, "Splitter should produce multiple chunks.")
        for chunk in chunks:
            self.assertEqual(chunk.metadata["role"], "manager", "Chunks must preserve role security metadata.")
            self.assertEqual(chunk.metadata["source"], "confidential_plan.docx")
        print(f"  [PASS] Chunking: {len(chunks)} chunks created with security metadata preserved.")


class TestRBACAndSecurity(unittest.TestCase):
    """Verifies server-side authorization and anti-spoofing."""

    def test_authorized_roles(self):
        # Known manager identity
        self.assertEqual(get_verified_role("Mukilan"), "manager")
        self.assertEqual(get_verified_role("admin"), "manager")
        # Known employee identity
        self.assertEqual(get_verified_role("Employee1"), "employee")
        self.assertEqual(get_verified_role("sriram"), "employee")
        print("  [PASS] Known user role verification.")

    def test_role_spoofing_prevention(self):
        # An employee claims to be manager in the request
        spoofed_role = get_verified_role("Employee1", claimed_role="manager")
        self.assertEqual(spoofed_role, "employee", "Server must reject client-claimed manager role for employee.")

        spoofed_role2 = get_verified_role("sriram", claimed_role="manager")
        self.assertEqual(spoofed_role2, "employee", "Server must reject privilege escalation.")
        print("  [PASS] Role spoofing defense: privilege escalation blocked.")

    def test_unknown_user_fallback(self):
        # An anonymous or unlisted user attempting to claim manager privileges
        self.assertEqual(get_verified_role("Attacker123", claimed_role="manager"), "employee")
        self.assertEqual(get_verified_role(None, claimed_role="manager"), "employee")
        self.assertEqual(get_verified_role("", claimed_role="manager"), "employee")
        print("  [PASS] Unknown and empty identities strictly default to lowest privilege.")


class TestFlaskAPISecurity(unittest.TestCase):
    """Verifies API endpoints and access controls using Flask test client."""

    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    def test_root_endpoint(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        print("  [PASS] Root endpoint response 200.")

    def test_empty_query_validation(self):
        # Empty query should return 400 Bad Request
        res = self.client.post('/query', json={"query": "", "username": "Employee1"})
        self.assertEqual(res.status_code, 400)
        data = res.get_json()
        self.assertIn("error", data)

        # Whitespace-only query
        res2 = self.client.post('/query', json={"query": "   ", "username": "Employee1"})
        self.assertEqual(res2.status_code, 400)

        # Non-JSON or malformed body
        res3 = self.client.post('/query', data="not json", content_type="text/plain")
        self.assertEqual(res3.status_code, 400)
        print("  [PASS] Query input validation: empty and malformed queries rejected with 400.")

    def test_casual_chat_response(self):
        res = self.client.post('/query', json={"query": "hello", "username": "Mukilan"})
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Nexus Core", res.data)
        print("  [PASS] Casual chat shortcut responds properly.")

    def test_logs_access_control(self):
        # Unauthorized employee request to /logs must be denied (403)
        res_denied = self.client.get('/logs', headers={"X-Username": "Employee1"})
        self.assertEqual(res_denied.status_code, 403, "Employee must be denied access to system audit logs.")

        # Employee claiming manager in Role header without valid manager username must still be denied (403)
        res_spoof = self.client.get('/logs', headers={"X-Username": "Employee1", "Role": "manager"})
        self.assertEqual(res_spoof.status_code, 403, "Role header spoofing must be denied.")

        # Authorized manager request to /logs must succeed (200)
        res_allowed = self.client.get('/logs', headers={"X-Username": "Mukilan"})
        self.assertEqual(res_allowed.status_code, 200, "Manager must be granted access to logs.")
        print("  [PASS] Audit logs RBAC: unauthorized access denied (403), manager permitted (200).")

    def test_document_view_rbac(self):
        # Ensure test document metadata is in place
        meta = load_doc_metadata()
        meta["restricted_plan.docx"] = {"role": "manager", "category": "Executive"}
        meta["public_guide.docx"] = {"role": "employee", "category": "General"}
        save_doc_metadata(meta)

        # Create dummy files in upload folder for test
        uploads_dir = app.config['UPLOAD_FOLDER']
        with open(os.path.join(uploads_dir, "restricted_plan.docx"), "w") as f:
            f.write("Confidential manager data.")
        with open(os.path.join(uploads_dir, "public_guide.docx"), "w") as f:
            f.write("Employee general guide.")

        # 1. Employee attempts to view manager document -> 403 Forbidden
        res_emp_denied = self.client.get('/documents/view/restricted_plan.docx', headers={"X-Username": "Employee1"})
        self.assertEqual(res_emp_denied.status_code, 403, "Employee must be forbidden from viewing manager document.")
        res_emp_denied.close()

        # 2. Employee viewing employee document -> 200 OK
        res_emp_ok = self.client.get('/documents/view/public_guide.docx', headers={"X-Username": "Employee1"})
        self.assertEqual(res_emp_ok.status_code, 200, "Employee should be able to view employee document.")
        res_emp_ok.close()

        # 3. Manager viewing manager document -> 200 OK
        res_mgr_ok = self.client.get('/documents/view/restricted_plan.docx', headers={"X-Username": "Mukilan"})
        self.assertEqual(res_mgr_ok.status_code, 200, "Manager should be able to view manager document.")
        res_mgr_ok.close()

        # Cleanup dummy files
        for f in ["restricted_plan.docx", "public_guide.docx"]:
            p = os.path.join(uploads_dir, f)
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass
        print("  [PASS] Document view RBAC: unauthorized document view blocked (403), authorized permitted (200).")

    def test_document_listing_rbac(self):
        # Ensure metadata has manager and employee files
        meta = load_doc_metadata()
        meta["EAD_Module_4.docx"] = {"role": "manager", "category": "Executive"}
        meta["MODULE_3.docx"] = {"role": "employee", "category": "General"}
        save_doc_metadata(meta)

        # Employee listing documents
        res_emp = self.client.get('/documents', headers={"X-Username": "Employee1"})
        self.assertEqual(res_emp.status_code, 200)
        emp_docs = [d["name"] for d in res_emp.get_json()]
        self.assertNotIn("EAD_Module_4.docx", emp_docs, "Employee document listing must NOT leak manager documents.")

        # Manager listing documents
        res_mgr = self.client.get('/documents', headers={"X-Username": "Mukilan"})
        self.assertEqual(res_mgr.status_code, 200)
        mgr_docs = [d["name"] for d in res_mgr.get_json()]
        if os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], "EAD_Module_4.docx")):
            self.assertIn("EAD_Module_4.docx", mgr_docs, "Manager must see manager documents.")
        print("  [PASS] Document listing RBAC: manager documents hidden from employee list.")

    def test_audit_log_recording(self):
        log_file = os.path.join(backend_dir, "audit_logs.json")
        initial_count = 0
        if os.path.exists(log_file):
            try:
                with open(log_file, "r") as f:
                    initial_count = len(json.load(f))
            except Exception:
                pass

        test_query = "Automated test audit check."
        self.client.post('/query', json={"query": test_query, "username": "Mukilan"})

        with open(log_file, "r") as f:
            logs = json.load(f)
        self.assertGreaterEqual(len(logs), initial_count + 1, "Audit log file should record new query.")
        last_log = logs[-1]
        self.assertEqual(last_log["username"], "Mukilan")
        self.assertEqual(last_log["role"], "manager")
        self.assertEqual(last_log["query"], test_query)
        print("  [PASS] Audit logging: query event recorded with user and role.")


def run_tests():
    print("\n==================================================")
    print("RUNNING NEXUS COMPREHENSIVE AUTOMATED TEST SUITE")
    print("==================================================")
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite()
    suite.addTest(loader.loadTestsFromTestCase(TestDocumentIngestion))
    suite.addTest(loader.loadTestsFromTestCase(TestRBACAndSecurity))
    suite.addTest(loader.loadTestsFromTestCase(TestFlaskAPISecurity))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    print("==================================================")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    print("==================================================\n")
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
