"""Trial step 1, READ: what Python alone can find in the essay (no model)."""
import json, re, sys
sys.path.insert(0, "/home/user/Content-Factory")
from factory.stages.script.common import numbers_in
t = open("article.md").read()
body = t.split("\n## Sources")[0]
heads = [(len(m.group(1)), m.group(2)) for m in re.finditer(r"^(#{1,3}) (.+)$", body, re.M)]
figs = re.findall(r"^\*\*Figure (\d+)\.\*\* (.+)$", body, re.M)
imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", body)
notes = sorted({int(n) for grp in re.findall(r"\^([\d,]+)\^", body) for n in grp.split(",")})
years = sorted(set(re.findall(r"\b(1[89]\d\d|20[0-3]\d)\b", body)))
nums = [raw for n, raw in numbers_in(re.sub(r"\^[\d,]+\^", "", body), raw=True)]
quotes = re.findall(r"“([^”]{12,160})”|\"([^\"]{12,160})\"", body)
bold = re.findall(r"^\*\*([^*]{8,90})\*\*", body, re.M)
inv = {"headings": heads, "figures": [(int(a), b[:70]) for a, b in figs], "images": len(imgs), "footnotes": len(notes),
       "years": years, "number_mentions": len(nums), "quoted_passages": [a or b for a, b in quotes], "bold_leadins": bold,
       "body_words": len(re.sub(r"\^[\d,]+\^", "", body).split())}
json.dump(inv, open("inventory.json", "w"), indent=1)
print("headings:", len(heads), [h[1][:38] for h in heads])
print("figures:", len(figs), "images:", len(imgs), "footnote ids:", len(notes), "years:", len(years), "number mentions:", len(nums))
print("quoted passages:", inv["quoted_passages"][:6])
print("bold lead-ins:", bold)
print("body words:", inv["body_words"])
