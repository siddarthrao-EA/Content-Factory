from factory import textfix as t

def eq(a, b):
    assert a == b, f"\n got: {a!r}\nwant: {b!r}"

# X-01
eq(t.tidy_ids({"facts": ["A047", "F005", "A047"], "analysis": ["A047", "the gap matters", "F5"]}), {"facts": ["F005"], "analysis": ["A047"]})
eq(t.tidy_ids({"facts": ["F096. A076."]}), {"facts": ["F096"]})
eq(t.single_fact("A009"), ""); eq(t.single_fact("fact F012"), "F012")
eq(t.tidy_all({"sections": [{"facts": ["A001"], "analysis": []}]}), {"sections": [{"facts": [], "analysis": ["A001"]}]})
# P-01
eq(t.strip_id_marks("Ninety-five percent failed (F005). The gap is real. F096. A076."), ("Ninety-five percent failed. The gap is real.", ["F005", "F096", "A076"]))
eq(t.strip_id_marks("Para one (F001, A002).\n\nPara two.")[0], "Para one.\n\nPara two.")
eq(t.strip_id_marks("Nothing here, Article 14 applies.")[0], "Nothing here, Article 14 applies.")
# S-01
eq(t.strip_brackets("The order is on screen [visual: SEC order]. See [NEXT EPISODE].", keep=["[NEXT EPISODE]"]), "The order is on screen. See [NEXT EPISODE].")
# X-02 / X-03
eq(t.british("On August 1, 2012 the judgment was analyzed; behaviors organized."), "On August 1, 2012 the judgement was analysed; behaviours organised.")
eq(t.british("Judgment of size and prize; seize the centre."), "Judgement of size and prize; seize the centre.")
eq(t.british("2 November 2021"), "November 2, 2021"); eq(t.british("November 2, 2021"), "November 2, 2021"); eq(t.british("2nd November 2021"), "November 2, 2021")
eq(t.british("the catalog and the program"), "the catalogue and the program")
eq(t.british("a centered, cataloged model; centering on Colorado's laboratory"), "a centred, catalogued model; centring on Colorado's laboratory")
eq(t.british_problems("the centre holds"), []); assert "judgement" in t.british_problems("a judgment call")[0]
eq(t.fix_strings({"text": "judgment on August 1, 2012", "facts": ["F001"], "items": ["color: 3"], "kind": "color"}, t.british),
   {"text": "judgement on August 1, 2012", "facts": ["F001"], "items": ["colour: 3"], "kind": "color"})
# P-12
eq(t.a_an("a approximately 25% fall, an user, a hour, a European firm, an 80% rate, a 95% rate, an unit"), "an approximately 25% fall, a user, an hour, a European firm, an 80% rate, a 95% rate, a unit")
# P-13
eq(t.percent_style("95 percent and 28 per cent", "sign"), "95% and 28%"); eq(t.percent_style("95% of 3 %", "word"), "95 percent of 3 percent")
# X-05
eq(t.source_dashes("MIT NANDA (2025) — based on 52 executive interviews"), "MIT NANDA (2025), based on 52 executive interviews")
# V-01 / V-03
eq(" ".join(t.int_words(304)), "three hundred and four"); eq(" ".join(t.int_words(1000000)), "one million")
eq(" ".join(t.int_words(1525)), "one thousand five hundred and twenty-five")
eq(t.number_words("In 2021 Zillow wrote down 304 million dollars, 25 percent of 1,800 homes at 6.9 percent."),
   "In twenty twenty-one Zillow wrote down three hundred and four million dollars, twenty-five percent of one thousand eight hundred homes at six point nine percent.")
eq(t.number_words("1848, 1921, 2024 and 2005; 2012 dollars"), "eighteen forty-eight, nineteen twenty-one, twenty twenty-four and two thousand and five; two thousand and twelve dollars")
eq(t.spoken_word_count("In 2021 it lost 304 million dollars"), 11)
# dates the facts do not give (ep02: the script opened "On January 1, 2021"; the article says "in 2021")
fact = "The Dutch Data Protection Authority fined the tax authority 2.75 million euros in 2021."
eq(t.given_dates("On January 1, 2021, the Dutch Data Protection Authority fined the tax authority.", fact), "In 2021, the Dutch Data Protection Authority fined the tax authority.")
eq(t.given_dates("It was fined on January 1, 2021 by the authority.", fact), "It was fined in 2021 by the authority.")
eq(t.given_dates("In January 2021 it was fined.", fact), "In 2021 it was fined.")
eq(t.given_dates("On January 1, 2021 it was fined.", "It was fined in January 2021."), "In January 2021 it was fined.")     # month given, day not
eq(t.given_dates("On October 29, 2018 a plane crashed.", "Lion Air crashed on October 29, 2018."), "On October 29, 2018 a plane crashed.")  # given: unchanged
eq(t.given_dates("On January 1, 2021 it was fined.", "It was fined."), "On January 1, 2021 it was fined.")              # the year is not given either: left for the checks
print("textfix: all tests pass")
