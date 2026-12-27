import unittest
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from src.career import detect, pdf_skills, ROLES
from src.assistant import interpret
from src.assessment import BANK


class Tools(unittest.TestCase):
    def test_pdf(self):
        b = BytesIO()
        c = Canvas(b)
        c.drawString(100, 600, "Python PostgreSQL, React and Java")
        c.save()
        self.assertEqual(pdf_skills(b.getvalue()), ["Python", "React", "SQL"])
        self.assertRaises(ValueError, pdf_skills, b"invalid")
        self.assertNotIn("SQL", detect("NoSQL"))

    def test_chat(self):
        self.assertEqual(interpret("free ones", "sql")[1], "sql")
        self.assertEqual(interpret("मुफ्त पाइथन कोर्स")[1], "python")
        for role in ROLES:
            self.assertEqual(interpret(role)[2], role)

    def test_quiz(self):
        for bank in BANK.values():
            self.assertEqual(len(bank), 4)
            for q, opts, idx, why in bank:
                self.assertTrue(opts.split("|")[idx] and why)
