import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.processors.details import enrich, kind, mode, months, pay, requirements, season, stack  # noqa: E402


class DetailsTest(unittest.TestCase):
    def test_kind_full_time_vs_student_on_real_titles(self):
        ft = "Full-time"
        self.assertEqual(kind("Data Engineer I", "our co-op alumni", "fulltime, internship"), ft)
        self.assertEqual(kind("IT Customer Support II", "", ""), ft)
        self.assertEqual(kind("Embedded Software Engineer - New Grad", "", ""), ft)
        self.assertEqual(kind("Graduate Environmental Scientist/Engineer", "", ""), ft)
        self.assertEqual(kind("Software Engineer, Test Infrastructure", "3+ years of experience in Python", ""), ft)
        self.assertEqual(kind("Tier 1 IT Support", "This is a permanent, full-time role", ""), ft)
        self.assertEqual(kind("Software Deployment Engineer", "", "", 60000.0, "yearly"), ft)
        self.assertEqual(kind("Website Developer", "", "fulltime, internship", 23.3, "hourly"), "Internship")
        self.assertEqual(kind("Data Annotation QA", "an 8-month co-op term for students", "fulltime"), "Co-op")
        self.assertEqual(kind("IT Support Technician", "", "contract", 55000.0, "monthly"), "Contract")
        self.assertEqual(kind("Help Desk", "", "parttime"), "Part-time")
        self.assertEqual(kind("Analyst", "Permanent residents may apply", ""), None)  # not a permanent role
        self.assertIsNone(kind("Geomatics Technologist", "", ""))

    def test_kind_ignores_past_experience_and_counts_finished_degrees(self):
        # glassdoor jl=1010341966474 (Tigercat): a full-time developer role, was tagged Co-op
        tigercat = (
            "**Skills and Experience:**\n* Hands-on experience with control systems, either through internships, "
            "co-op programs, or projects, is an asset\n**Qualifications:**\n* Bachelor's degree in computer science, "
            "software engineering, electrical engineering"
        )
        self.assertEqual(kind("Electronic Systems Software Developer", tigercat, "fulltime", 32.0, "hourly"), "Full-time")
        self.assertEqual(kind("Developer", "Join our 8-month co-op term. Currently pursuing a Bachelor's degree", ""),
                         "Co-op")

    def test_kind_co_op_or_internship_titles(self):
        # indeed jk=92b5dd6bff692462 (BDO): either kind of student may apply, so the posting is both
        self.assertEqual(kind("Co-op or Intern, Full-Stack Developer (January 2027)", "", ""), "Co-op / Internship")
        self.assertEqual(kind("Risk Management - Intern / Co-Op", "", ""), "Co-op / Internship")
        self.assertEqual(kind("Software Engineer Co-op", "", ""), "Co-op")
        self.assertEqual(kind("Data Intern", "", ""), "Internship")

    def test_kind(self):
        self.assertEqual(kind("Software Engineer Co-op", "", ""), "Co-op")
        self.assertEqual(kind("Stagiaire en développement cloud", "", ""), "Internship")
        self.assertEqual(kind("Software Development Student", "a 4 month co-op term", ""), "Co-op")
        self.assertEqual(kind("Student Analyst", "", "fulltime, internship"), "Internship")
        self.assertEqual(kind("Data Engineer I", "our co-op and intern alumni", "fulltime, internship"), "Full-time")

    def test_mode(self):
        self.assertEqual(mode("Hybrid: 3 days on-site", False), "Hybrid")
        self.assertEqual(mode("anything", True), "Remote")
        self.assertEqual(mode("work on-site in Toronto, no remote", False), "On-site")
        self.assertEqual(mode("Remote, Canada", False), "Remote")
        self.assertIsNone(mode("Toronto, ON", False))

    def test_pay(self):
        self.assertEqual(pay(23.0, 37.0, "hourly", "CAD", "direct_data"), "$23–37/hr")
        self.assertEqual(pay(24.45, 30.6, "hourly", "CAD", "direct_data"), "$24.45–30.60/hr")
        self.assertEqual(pay(28.5, 28.5, "hourly", "CAD", "direct_data"), "$28.50/hr")
        self.assertEqual(pay(60000.0, float("nan"), "yearly", "USD", "direct_data"), "USD 60,000/yr")
        self.assertEqual(pay(6000.0, 6000.0, "monthly", "CAD", "direct_data"), "$6,000/mo")
        self.assertIsNone(pay(113500.0, 141750.0, "yearly", "CAD", "estimated"))
        self.assertIsNone(pay(float("nan"), None, None, None, None))

    def test_term(self):
        self.assertEqual(season("Deep Learning Intern - Summer 2027", ""), "Summer 2027")
        self.assertEqual(season("Intern", "starting in the Autumn term 2027"), "Fall 2027")
        self.assertEqual(months("Software Development Student (4 Months)", ""), "4")
        self.assertEqual(months("Co-op", "a 12-16 month placement"), "12–16")
        self.assertIsNone(months("Co-op", "3 years of experience, 40 months ago"))

    def test_stack_avoids_plain_english(self):
        text = "Python and React. You will excel at this. Spring 2027 term. C++ and C# a plus. Node.js, AWS."
        self.assertEqual(stack(text), ["Python", "C++", "C#", "React", "Node.js", "AWS"])
        self.assertIsNone(stack("Great communication skills"))

    def test_requirements_from_real_postings(self):
        self.assertEqual(
            requirements("* Must be eligible for registration with the Controlled Goods Program; "
                         "* Must be eligible to obtain a government of Canada security clearance"),
            ["Security clearance", "Controlled Goods (CGP)"],
        )
        self.assertEqual(
            requirements("Currently enrolled in a co-op program in Computer Science. 3rd or 4th year students. "
                         "Minimum overall GPA of 3.0. Bilingual proficiency in English and French is required."),
            ["School co-op program required", "French required", "3rd/4th year", "Min GPA 3.0"],
        )
        self.assertEqual(requirements("Have a minimum average of 70% GPA (B-). Be returning to full-time in person "
                                      "studies"), ["Must return to school after", "Min average 70%"])
        self.assertEqual(requirements("Currently pursuing an undergraduate degree"), ["Undergrad only"])
        self.assertEqual(requirements("Pursuing a Master's or PhD in CS"), ["Grad students only (Master's/PhD)"])
        # indeed jk=80ae48f5f8db5711 (NVIDIA): "BS" abbreviation was missed
        self.assertEqual(requirements("**What we need to see:**\n* Pursuing BS in Computer Science or equivalent "
                                      "program area"), ["Undergrad only"])
        self.assertEqual(requirements("Currently enrolled in a BEng or BASc program"), ["Undergrad only"])
        self.assertEqual(requirements("Pursuing an MSc or PhD in Machine Learning"),
                         ["Grad students only (Master's/PhD)"])
        self.assertIsNone(requirements("Pursuing a BS, MS, or PhD in Computer Science"))
        self.assertIsNone(requirements("Proficient with MS Office. BA team experience."))
        self.assertEqual(requirements("* Completed 2nd year of Computer Science"), ["2nd year"])
        self.assertEqual(requirements("students in 3rd or 4th year, or completed second year of study"),
                         ["2nd/3rd/4th year"])

    def test_requirements_ignore_preferences(self):
        # A preference is not a requirement: everyone may apply, so no tag may say otherwise.
        # indeed jk=4774ff13e5277351, glassdoor jl=1010342185092 (and 4 more postings with the same sentence)
        self.assertIsNone(requirements(
            "We encourage all qualified applicants to apply, however preference will be given to Canadian citizens "
            "and permanent residents of Canada."))
        self.assertIsNone(requirements("A valid driver's licence is considered an asset"))  # glassdoor jl=1010343281787
        self.assertIsNone(requirements("Valid Class 5 Drivers License is desirable, but not required"))  # jk=974a133bef040689
        self.assertIsNone(requirements(  # glassdoor jl=1010311770274
            "Depending on the requirements of the position, preference may be given to candidates who are able to "
            "efficiently qualify for Government security clearances."))
        self.assertIsNone(requirements(  # cohere (ashby)
            "Security Clearance: Active Top Secret clearance strongly preferred; candidates eligible and willing to "
            "obtain clearance will also be considered."))
        self.assertIsNone(requirements("Preferred to have a Federal Reliability/Secret Security Clearance Certificate."))
        self.assertIsNone(requirements("Preference will be given to students registered in a Co-Op program."))  # jk=25936435632aca0d
        self.assertIsNone(requirements("BC Drivers License (preferred)"))
        self.assertIsNone(requirements("Minimum GPA of 3.0 is preferred."))
        self.assertIsNone(requirements("Preference will be given to 3rd year students."))
        # Preferring one level still lets the other apply, so neither level gets an "only" tag.
        self.assertIsNone(requirements(
            "Open to undergraduate students. Preference will be given to students pursuing a Master's degree."))

    def test_requirements_keep_stated_requirements_beside_preferences(self):
        self.assertEqual(requirements("Must be a Canadian citizen or permanent resident."), ["Citizens / PR only"])
        # glassdoor jl=1010336973865: the asset is English; French is required
        self.assertEqual(requirements("French language is essential, proficiency in English is an asset."),
                         ["French required"])
        # indeed jk=67e235686c626e1b: "preferred" is the licence class, the licence itself is required
        self.assertEqual(requirements(
            "Have a valid Ontario Class Driver's License (preferred Class \"G\") with a reliable vehicle"),
            ["Driver's licence"])
        self.assertEqual(requirements("The ideal candidate must hold a valid driver's licence."), ["Driver's licence"])
        self.assertEqual(requirements("Must be currently enrolled in a co-op program. Experience with SQL is an asset."),
                         ["School co-op program required"])
        # glassdoor jl=1010295781844: the preference after " / " is about the program, not returning to school
        self.assertEqual(requirements(
            "Must be currently enrolled AND returning to full-time studies after the work term / Environmental "
            "Engineering program being preferred"), ["Must return to school after"])

    def test_french_required_only_when_french_itself_is_required(self):
        for either_or_aside in [
            # indeed jk=a495ad18ef5c08ca: either language will do
            "Although the position language requirement is English or French essential, we do encourage everyone "
            "to improve their second language proficiency",
            "French or English is required.",
            # glassdoor jl=1010333334265: "required" is English's, French is only preferred
            "Bilingualism in English (required) and French (preferred)",
            "Coordinating French translations when required.",  # "when required" means if needed
            "Explain processes in verbal form in English and French when required.",
            "Supports conversation security and bilingual behaviour where required.",
        ]:
            self.assertIsNone(requirements(either_or_aside), either_or_aside)
        for required in [
            "Bilingual in French is Required, English is preferred.",
            "Bilingualism (French and English) is required",
            # indeed jk=4d86db4c3b2e0c09: a bracket after English that isn't the requirement word
            "Fluency in both French and English (written and spoken) is required, as this role involves regular "
            "interaction with partners",
            "Fluency in English and French (spoken and written) required",
            "Language: * French (required)",
            "Must be able to speak and write fluent English and French",
        ]:
            self.assertEqual(requirements(required), ["French required"], required)

    def test_requirements_ignore_boilerplate(self):
        self.assertIsNone(requirements(
            "without regard to age, ancestry, citizenship status, disability. Legally eligible to work in Canada. "
            "French/English Bilingual Requirement: No. Pursuing an undergraduate or graduate degree. "
            "Bilingual (French Speaking) would be an asset but not required. "
            "Bachelor's degree in Accounting. Expected target for the first year in this position."))

    def test_undergraduate_or_higher_is_a_floor_not_undergrad_only(self):
        # Capital One "Intern, Financial Analyst - Summer 2027" (indeed jk=620d0fd6a1ac2e4d) was tagged Undergrad only.
        self.assertIsNone(requirements(
            "Basic Qualifications\n* Currently enrolled in an undergraduate degree or higher from an accredited "
            "university\nPreferred Qualifications\n* Previous internship/co-op experience"))
        self.assertEqual(requirements("You must be currently enrolled in an undergraduate program."), ["Undergrad only"])

    def test_enrich_handles_missing_columns(self):
        df = enrich(pd.DataFrame([{"title": "SWE Co-op", "job_url": "a"}]), "2026-12-03")
        row = df.iloc[0]
        self.assertEqual((row["kind"], row["mode"], row["pay"], row["scraped"]), ("Co-op", None, None, "2026-12-03"))


if __name__ == "__main__":
    unittest.main()
