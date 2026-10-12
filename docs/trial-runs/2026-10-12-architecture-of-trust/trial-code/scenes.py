"""Trial script, second pass (after the checks found 8 problems in the first)."""
S = {}
S[1] = [
    ("On October 2, 2023, a Cruise robotaxi in San Francisco failed to register a pedestrian pinned beneath it, and dragged her roughly 20 feet.", ["F033", "F034"], [], "hook", ("evidence", "event", "October 2, 2023: a Cruise robotaxi, San Francisco")),
    ("Trust in a fully self-driving car among American drivers fell from 15 percent in 2022 to 9 percent in 2023.", ["F006", "F007"], [], "none", ("evidence", "chart", "AAA trust line, 2022 to 2023")),
    ("The underlying technology had not changed in between.", [], ["A026"], "none", ("tone", "statement", "Nothing else had changed")),
    ("The timing, and the industry's own statements, point to a single event.", ["F011"], [], "none", ("evidence", "statement", "One event")),
    ("This video establishes why trust in an autonomous system carries a price, whether or not anyone budgets for it.", [], ["A024", "A027"], "promise", ("tone", "statement", "The question of the video")),
]
S[2] = [
    ("In April 2025, KPMG and the University of Melbourne published a survey of more than 48,000 people in 47 countries.", ["F001", "F002"], [], "none", ("evidence", "number", "48,000 people, 47 countries")),
    ("66 percent said they already use AI regularly.", ["F003"], [], "none", ("evidence", "chart", "bar: 66 percent use AI regularly")),
    ("Only 46 percent said they are willing to trust it.", ["F004"], [], "none", ("evidence", "chart", "bar: 46 percent willing to trust")),
    ("That 20-point gap is the entire subject of this video.", ["F005"], [], "none", ("evidence", "number", "the 20-point gap, bracketed")),
]
S[3] = [
    ("Annette Baier's 1986 paper, Trust and Antitrust, is widely treated as the paper that opened the study of trust in philosophy.", ["F013"], [], "none", ("evidence", "slot", "Ethics, 1986: Baier, Trust and Antitrust")),
    ("Baier defines trust as accepted vulnerability to another's power to harm one.", ["F014"], [], "none", ("evidence", "evidence", "the definition, highlighted word by word")),
    ("Trust needs discretion: a vending machine has none, so it either dispenses or it does not.", ["F015"], [], "none", ("evidence", "comparison", "vending machine: nothing to judge")),
    ("When a machine keeps a coin, that is annoyance: a probability did not go the right way.", ["F016"], [], "none", ("evidence", "comparison", "vending machine: disappointment")),
    ("When a trusted doctor turns out negligent, an expectation of goodwill, not just competence, has been violated.", ["F017"], [], "none", ("evidence", "comparison", "doctor: betrayal")),
    ("Richard Holton's 1994 gloss makes that the test: trust is present wherever the failure is betrayal, not a mere let-down.", ["F018"], [], "none", ("evidence", "statement", "The test: betrayal, not let-down")),
    ("Whether any of this applies to software is contested, but the goodwill question lands on the organisation that built and operates the system, not on the model.", ["F020"], ["A028"], "none", ("evidence", "structure", "person, then organisation and architecture, model inside")),
]
S[4] = [
    ("An autonomous system stands in for thousands of decisions that nobody audits one by one.", [], ["A029"], "none", ("tone", "statement", "Thousands of decisions")),
    ("For that scale, the better guide is Niklas Luhmann, who in 1968 defined trust as a mechanism for reducing complexity.", ["F021"], [], "none", ("evidence", "statement", "Luhmann, 1968: trust reduces complexity")),
    ("Personal trust comes from repeated dealings with a known individual.", ["F022"], [], "none", ("evidence", "comparison", "personal trust")),
    ("System trust attaches to an apparatus nobody has seen inside, such as a currency or an airline.", ["F022"], [], "none", ("evidence", "comparison", "system trust")),
    ("A bank balance is trusted because of regulation, deposit insurance and institutional accountability, not because anyone audited the bank.", ["F023"], [], "none", ("evidence", "structure", "bank: regulation, insurance, accountability")),
    ("A robotaxi rider extends the same trust to the sensors, the code, the escalation paths and the organisation behind them.", ["F024"], [], "none", ("evidence", "structure", "robotaxi: sensors, code, escalation, organisation")),
    ("When a public failure breaks system trust, the uncertainty can no longer be set aside, everyone verifies from scratch, and the end of that chain is non-adoption.", ["F025"], ["A001"], "none", ("evidence", "process", "public failure, uncertainty, re-verify, non-adoption")),
    ("In the author's reading, that chain describes the whole robotaxi industry after October 2023, not only Cruise.", ["F033"], ["A002"], "none", ("evidence", "chart", "the AAA dip under the chain")),
]
S[5] = [
    ("In 1972, Kenneth Arrow wrote that virtually every commercial transaction carries an element of trust, and in 1974 he called trust an important lubricant of a social system.", ["F026", "F027"], [], "none", ("evidence", "event", "1972 and 1974: Arrow")),
    ("Oliver Williamson's 1993 paper treats trust as the variable that sets how much an organisation spends on contracting, monitoring and enforcement.", ["F028"], [], "none", ("evidence", "event", "1993: Williamson")),
    ("In 1997, Stephen Knack and Philip Keefer studied 29 market economies and found generalised trust strongly associated with growth and investment.", ["F029", "F030"], [], "none", ("evidence", "number", "29 market economies, 1997")),
    ("Francis Fukuyama's 1995 book adds that a society's radius of trust shapes the kind of firm it can build.", ["F031"], [], "none", ("evidence", "event", "1995: Fukuyama")),
    ("Together they say that trust lowers the cost of every exchange it touches, and that a firm which must verify everything cannot grow beyond what one person can check.", [], ["A003"], "none", ("evidence", "structure", "four names converge on one verdict")),
    ("That is the constraint an autonomous system exists to remove.", [], ["A004"], "none", ("tone", "statement", "The constraint to remove")),
]
S[6] = [
    ("The first part of this series argued that genuine autonomy needs judgement and action, and that most enterprise systems do not reach action.", [], ["A005"], "none", ("tone", "statement", "Judgement, then action")),
    ("Each time an organisation lets a system act, it accepts a vulnerability it cannot fully verify, and without trust every decision reverts to human verification.", [], ["A006", "A007"], "none", ("tone", "statement", "Trust makes executive agency affordable")),
    ("The KPMG data shows how thin that foundation is.", [], ["A008"], "none", ("tone", "statement", "How thin the foundation is")),
    ("66 percent of respondents rely on AI output without evaluating its accuracy, and 56 percent report mistakes at work because of it.", ["F032"], [], "none", ("evidence", "number", "66 percent rely without checking, 56 percent report mistakes")),
    ("That is dependence without trust, and it snaps hardest when something goes publicly wrong.", [], ["A008"], "none", ("tone", "statement", "Dependence without trust")),
    ("The AAA series suggests trust is a shared resource: one firm's failure depleted it for the category, and it was still only 13 percent in 2025.", ["F006", "F007", "F008"], ["A009"], "none", ("evidence", "chart", "AAA line completes: 15, 9, 13 percent")),
    ("The next question is what that costs when it breaks, and two real failures answer it.", [], [], "none", ("tone", "statement", "What does it cost when it breaks?")),
]
S[7] = [
    ("On October 2, 2023, a pedestrian was struck by a human-driven vehicle and thrown into the path of a Cruise robotaxi, which braked.", ["F033", "F034"], [], "none", ("evidence", "event", "October 2, 2023: the robotaxi braked")),
    ("Its perception system did not register that a person was pinned beneath it, and as it pulled over it dragged her roughly 20 feet.", ["F034"], [], "none", ("evidence", "event", "the perception system did not register her")),
    ("That was an ability failure: the system's competence did not match the situation.", ["F043"], [], "none", ("evidence", "statement", "Ability failure")),
    ("California's DMV found that Cruise had withheld roughly 7 seconds of video showing the dragging.", ["F035"], [], "none", ("evidence", "evidence", "DMV finding: 7 seconds withheld")),
    ("A third-party investigation found that more than 100 Cruise employees, including senior leadership and legal counsel, knew the vehicle had dragged the victim.", ["F036"], [], "none", ("evidence", "number", "more than 100 employees knew")),
    ("None of them disclosed it in meetings the next day with the mayor's office, NHTSA and the DMV.", ["F037"], [], "none", ("evidence", "event", "the next day: three meetings, no disclosure")),
    ("That was an integrity failure: the organisation did not do what it represented itself as doing.", [], ["A010"], "none", ("evidence", "statement", "Integrity failure")),
    ("Within 3 weeks, California suspended Cruise's operating permits, and in November 2023 the CEO, Kyle Vogt, resigned.", ["F038", "F039"], [], "none", ("evidence", "event", "permits suspended, CEO resigns")),
    ("In December 2023, 900 employees, 24 percent of the workforce, lost their jobs.", ["F040"], [], "none", ("evidence", "number", "900 employees, 24 percent")),
    ("By late 2024, General Motors had ended the robotaxi programme, after reported losses above $10 billion.", ["F042"], [], "none", ("evidence", "number", "more than $10 billion in reported losses")),
]
S[8] = [
    ("Boeing's 737 MAX carried an automated system, MCAS, built to compensate for larger, repositioned engines.", ["F045"], [], "none", ("evidence", "process", "engines moved, handling changed, MCAS added")),
    ("MCAS could repeatedly push the nose down based on one angle-of-attack sensor, with no redundant check on it.", ["F046", "F047"], [], "none", ("evidence", "process", "one sensor, MCAS, nose down, no second check")),
    ("Lion Air Flight 610 crashed on October 29, 2018, and Ethiopian Airlines Flight 302 on March 10, 2019.", ["F048", "F049"], [], "none", ("evidence", "event", "two dates, two flights")),
    ("The 346 deaths led to a 20-month worldwide grounding.", ["F050"], [], "none", ("evidence", "number", "346, then 20 months")),
    ("The root cause was an ability failure. An integrity failure sat on top of it.", [], ["A011"], "none", ("evidence", "statement", "Ability, then integrity")),
    ("Boeing had not described MCAS in the flight manuals, and most pilots flying the plane did not know the system existed.", ["F051"], [], "none", ("evidence", "statement", "Not in the manuals")),
    ("A December 2020 Senate committee report found that Boeing and FAA officials had, in its words, established a pre-determined outcome for MCAS re-certification testing.", ["F052"], [], "none", ("evidence", "evidence", "Senate committee report, December 2020")),
    ("Formal penalties came to about $2.7 billion: a $2.5 billion agreement with the Department of Justice and a $200 million SEC fine.", ["F053", "F054", "F055"], [], "none", ("evidence", "chart", "bar: $2.7 billion in formal penalties")),
    ("Estimated total costs exceed $20 billion, so the penalties were under 14 percent of the bill.", ["F056", "F057"], [], "none", ("evidence", "chart", "bar: $20 billion and more in total cost")),
    ("Roughly $25 billion to $28 billion in market value was erased within days of the second crash.", ["F058", "F059"], [], "none", ("evidence", "chart", "bars: $25 to 28 billion erased, up to $53 billion at risk")),
]
S[9] = [
    ("In both cases a real technical limitation existed, and on its own it was a serious but survivable engineering problem.", [], ["A012"], "none", ("evidence", "comparison", "Cruise and Boeing: the technical limitation")),
    ("In both cases the organisation obscured, minimised or concealed where the system's authority and limits actually sat.", [], ["A012"], "none", ("evidence", "comparison", "Cruise and Boeing: what was concealed")),
    ("The cost of broken trust fell on every stakeholder group: the organisation, customers and the public, employees and shareholders.", ["F061"], [], "none", ("evidence", "comparison", "grid: who paid, by stakeholder")),
    ("At Cruise, most of the employees who lost their jobs had nothing to do with the disclosure decisions.", ["F060", "F040"], [], "none", ("evidence", "slot", "the employees")),
    ("In the author's reading, the ability failures were engineering problems that serious companies recover from, and the integrity failures made them existential for the companies.", [], ["A013"], "none", ("evidence", "comparison", "matrix: ability recoverable, integrity existential")),
    ("A framework from 1995 gives that split a structure.", ["F062"], [], "none", ("tone", "statement", "A framework gives it a structure")),
]
S[10] = [
    ("In 1995, Roger Mayer, James Davis and David Schoorman broke trustworthiness into three independent parts, so a party can be highly competent and still untrustworthy.", ["F062", "F066"], [], "none", ("evidence", "ranking", "three layers appear: ability, integrity, benevolence")),
    ("Ability is competence at the task, integrity is doing what is said, consistently and verifiably, and benevolence is orientation toward the other party's good beyond contractual obligation.", ["F063", "F064", "F065"], [], "none", ("evidence", "ranking", "three definitions, one per layer")),
    ("Ability is a measurement layer: confidence scores, calibration curves and accuracy figures that make competence a checkable fact in production.", [], ["A014"], "none", ("evidence", "ranking", "first layer: measurement")),
    ("Integrity is an audit layer: immutable decision logs and explainability outputs, so documented behaviour and actual behaviour cannot silently diverge.", [], ["A015"], "none", ("evidence", "ranking", "second layer: audit")),
    ("Benevolence is a fail-safe layer: the kill switch, the escalation path and the human oversight gate that Article 14 of the EU AI Act requires for high-risk systems.", ["F067"], ["A016"], "none", ("evidence", "ranking", "third layer: fail-safe")),
    ("In the author's reading, that layer was absent at Cruise when the sensor missed a person, and at Boeing, where MCAS could act on one sensor alone.", [], ["A017"], "none", ("evidence", "ranking", "Cruise and Boeing fall onto the layers")),
    ("A written policy that a system defers to a human is not an architecture that makes deferring the only possible outcome.", [], ["A018"], "none", ("evidence", "statement", "Policy is not architecture")),
]
S[11] = [
    ("Asking a vendor whether its system is trustworthy gets the same answer from every vendor, and the vendor may even believe it.", [], ["A019"], "none", ("tone", "statement", "Is it trustworthy? Yes.")),
    ("Three requests replace that question, one for each layer.", [], ["A020"], "none", ("evidence", "ranking", "three requests, three layers")),
    ("First, a metric that makes the system's ability checkable in production, not only at launch.", [], ["A020"], "none", ("evidence", "comparison", "ability: show me the metric")),
    ("Second, an audit trail that makes any gap between the documentation and the system's behaviour structurally visible.", [], ["A020"], "none", ("evidence", "comparison", "integrity: show me the audit trail")),
    ("Third, the point in the architecture where the system's authority is bounded by something other than its own judgement, enforced in code and not in a policy document.", [], ["A020"], "none", ("evidence", "comparison", "benevolence: show me the boundary")),
    ("None of the three requires trusting the vendor's intentions. All three require the vendor to show an artefact.", [], ["A021"], "none", ("evidence", "statement", "An artefact, not an intention")),
]
S[12] = [
    ("The evidence has limits: Cruise and Boeing are not clean natural experiments, and the AAA timing is strongly suggestive of causation, not proof.", [], ["A022", "A023"], "none", ("tone", "statement", "The limits of the evidence")),
    ("What the cases support is narrower: the ability failures were engineering problems, and a missing or defeated integrity layer made them existential.", [], ["A013"], "none", ("evidence", "ranking", "integrity layer highlighted")),
    ("In the author's reading, trust is a load-bearing input to an autonomous system's economics, like capital or compute.", [], ["A024"], "none", ("evidence", "ranking", "the stack completes")),
    ("Skipping the architecture that makes it inspectable only defers the cost, unpriced and unowned.", [], ["A024"], "none", ("evidence", "statement", "Deferred, unpriced, unowned")),
    ("In the author's reading, the bill for October 2, 2023 was one company's decision not to disclose 7 seconds of video.", ["F033", "F035"], ["A025"], "none", ("evidence", "number", "7 seconds withheld")),
    ("The price was an industry trust figure cut by 40 percent.", ["F009", "F006", "F007"], ["A025"], "none", ("evidence", "number", "15 to 9 percent, a 40 percent fall")),
    ("Can The Engineer point to the metric that makes ability checkable in production?", [], ["A014", "A020"], "role_question", ("evidence", "slot", "The Engineer")),
    ("Can The Architect show the audit trail that exposes any gap between documentation and behaviour?", [], ["A015", "A020"], "role_question", ("evidence", "slot", "The Architect")),
    ("Can The Principal name what, other than the system's own operator, can stop it?", [], ["A016", "A020"], "role_question", ("evidence", "slot", "The Principal")),
    ("The next episode tests the same idea against real regulatory requirements: [NEXT EPISODE]", ["F068"], [], "next_episode", ("tone", "statement", "Next episode")),
]
