"""The rules ledger in code (docs/rules-ledger.md): R-001 to R-004."""
from factory import rules as R

PROMISE = "This video establishes why trust in an autonomous system carries a price, whether or not anyone budgets for it."

# R-001: the unit follows the claim
assert R.r001_unit_follows_claim(PROMISE, "66%. 46%. 9%. Why trust in autonomous AI has a price")        # the title as first sent
assert len(R.r001_unit_follows_claim(PROMISE, "66%. 46%. 9%.")) == 3
assert not R.r001_unit_follows_claim(PROMISE, "$10 billion. $20 billion. Why trust in autonomous AI has a price")
assert not R.r001_unit_follows_claim(PROMISE, "$2.7 billion. $20 billion. Why trust in autonomous AI has a price")
assert not R.r001_unit_follows_claim(PROMISE, "Why trust in an autonomous system carries a price")       # no numbers: fine
assert not R.r001_unit_follows_claim("95%. 80%. 28%. Why autonomous AI keeps failing", "95%. 80%. 28%")  # a failure is a rate
assert not R.r001_unit_follows_claim(PROMISE, "In 2023: $5 million")                                       # a year is not an amount
assert not R.r001_unit_follows_claim("why it costs", "€35 million. £2 billion")                            # every currency counts

# R-002: a number is shown only once it has been said
said = "On October 2, 2023, a robotaxi dragged her roughly 20 feet. Trust fell from 15 percent in 2022 to 9 percent in 2023."
assert not R.r002_unsaid_numbers("October 2, 2023", said)
assert not R.r002_unsaid_numbers("15 and 9", said)
assert R.r002_unsaid_numbers("66%. 46%. 9%.", said) == ["66", "46"]
assert R.r002_unsaid_numbers("$2.5 billion", "a $2.5 billion agreement") == []
assert R.r002_unsaid_numbers("$53 billion", "a $2.5 billion agreement") == ["53 billion"]
assert not R.r002_unsaid_numbers("3 months", "three months")                                              # small words count as said
assert not R.r002_unsaid_numbers("no numbers here", "")

# R-003: a price is an absolute amount, not a percentage
assert R.r003_price_as_percent("The price rose 40 percent")
assert not R.r003_price_as_percent("The price rose to $9 million, up 40 percent")
assert not R.r003_price_as_percent("Trust fell 40 percent")

# R-004 (flag only): a screen that only repeats the sentence
sentence = "The failure was not only a lack of model quality."
assert R.r004_restates(sentence, "The failure was not only a lack of model quality.")
assert not R.r004_restates(sentence, "Structural failure")
assert not R.r004_restates(sentence, "Model quality")                                                     # too short to be a repeat

assert set(R.RULES) == {"R-001", "R-002", "R-003", "R-004"}
print("rules: all tests pass")
