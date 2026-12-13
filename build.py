#!/usr/bin/env python3
"""PropertyTaxFigure static site generator. No dependencies. Writes ./dist."""
import csv, json, html, os, shutil, re, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, 'dist')
SITE = 'https://propertytaxfigure.com'
NAME = 'PropertyTaxFigure'
PUB = 'ca-pub-9418029122617080'
UPDATED = '2026-12-13'
UPDATED_TXT = 'December 13, 2026'
DATA_NOTE = 'Census ACS 2020–2024 five-year estimates'  # keep in step with ACS_YEAR

e = html.escape

def slug(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

# ---------- data ----------
states = []
for r in csv.DictReader(open(os.path.join(ROOT, 'data/census_states.csv'))):
    if r['state'] == 'Puerto Rico': continue
    t, v, i = int(r['median_tax']), int(r['median_value']), int(r['median_income'])
    states.append({'state': r['state'], 'tax': t, 'value': v, 'income': i, 'rate': round(t / v * 100, 2), 'inc_share': round(t / i * 100, 1)})
_rank = [x for x in sorted(states, key=lambda x: -x['tax'] / x['value']) if x['state'] != 'District of Columbia']
for n, x in enumerate(_rank, 1): x['rank'] = n
for x in states: x.setdefault('rank', None)
import statistics
US_MEDIAN_STATE_RATE = round(statistics.median(x['tax'] / x['value'] * 100 for x in states if x['state'] != 'District of Columbia'), 2)
LIVE = {'California': '/california/', 'Florida': '/florida/', 'Illinois': '/illinois/', 'Michigan': '/michigan/', 'New Jersey': '/new-jersey/', 'New York': '/new-york/', 'Ohio': '/ohio/', 'Texas': '/texas/'}
RATES_URL = '/property-tax-rates-by-state/'  # state pages built so far

def load_counties(state):
    """County medians for one state from the Census ACS download. 10001 = Census top code for "$10,000 or more"."""
    out = []
    for r in csv.DictReader(open(os.path.join(ROOT, 'data/census_counties.csv'))):
        if r['state'] != state or not r['median_tax'] or not r['median_value']:
            continue
        tax, val = int(r['median_tax']), int(r['median_value'])
        capped = tax >= 10001
        if capped: tax = 10000
        out.append({'name': r['county'], 'value': val, 'tax': tax, 'capped': capped, 'rate': round(tax / val * 100, 2)})
    return out
ACS_YEAR = next(csv.DictReader(open(os.path.join(ROOT, 'data/census_counties.csv'))))['acs_year']
ca_counties = load_counties('California')

# ---------- shared html ----------
FONTS = ''
def head(title, desc, path, schema):
    assert len(title) <= 60, (title, len(title))
    ld = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in schema)
    return f'''<!doctype html><html lang="en-US"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{SITE}{path}"><meta property="og:type" content="website">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={PUB}" crossorigin="anonymous"></script>
{ld}</head><body>'''

HEADER = f'''<header class="site-head"><div class="wrap">
<a class="brand" href="/"><svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><rect x="1" y="1" width="24" height="24" rx="5" fill="#1f4a3f"/><path d="M6 13.5 13 7l7 6.5V20H6z" fill="none" stroke="#e9dcc0" stroke-width="1.6" stroke-linejoin="round"/><path d="M10.5 20v-4.5h5V20" fill="none" stroke="#a07a35" stroke-width="1.6"/></svg><span>PropertyTax<b>Figure</b></span></a>
<nav class="nav" aria-label="Main"><a href="/#states" class="hide-sm">States</a><a href="/property-tax-rates-by-state/" class="hide-sm">Rates by state</a><a href="/methodology/">Methodology</a></nav>
</div></header>'''

FOOTER = f'''<footer class="site-foot"><div class="wrap">
<div>© 2026 {NAME}. Edited by Zubary A.</div>
<nav aria-label="Footer"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/methodology/">Methodology</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><a href="/disclaimer/">Disclaimer</a><a href="#" id="cmp-link">Privacy choices</a></nav>
<p class="disclaim">Estimates are for general information only and are not tax, legal or financial advice. Your county sets your actual bill.</p>
</div></footer>
<script src="/assets/calc.js" defer></script></body></html>'''

def crumbs(items):
    parts = [f'<a href="{u}">{e(t)}</a>' if u else e(t) for t, u in items]
    return '<p class="crumbs">' + ' / '.join(parts) + '</p>'

def bc_schema(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": t, **({"item": SITE + u} if u else {})} for i, (t, u) in enumerate(items)]}

def faq_html(faqs):
    return '<section class="faq" id="faq"><h2>Frequently asked questions</h2>' + ''.join(
        f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faqs) + '</section>'

def faq_schema(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}

def byline():
    return f'<p class="byline">By <a href="/about/">Zubary A.</a>, editor · Last reviewed {UPDATED_TXT} · Data: {DATA_NOTE}</p>'

def write(path, content):
    full = os.path.join(DIST, path.strip('/'), 'index.html') if not path.endswith('.html') else os.path.join(DIST, path.strip('/'))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w').write(content)

def usd(n): return '$' + format(int(round(n)), ',')

# ---------- California ----------
CA_FAQS = [
 ("What is the property tax rate in California?",
  "The base rate is 1% of assessed value, set by Proposition 13. Voter-approved bonds and local charges are added on top, so most bills total a little more than 1%. Across the state, homeowners typically pay about 0.70% of their home's value, because many assessed values are below market value."),
 ("How much is property tax on a $500,000 house in California?",
  "At the 1% base rate, a $500,000 home with the $7,000 homeowners' exemption pays about $4,930 a year. Your area's voter-approved bond rate and fixed charges are added to that."),
 ("When are California property taxes due?",
  "The first installment is due November 1 and becomes late after 5 p.m. on December 10. The second is due February 1 and becomes late after 5 p.m. on April 10. A 10% penalty applies to a late installment."),
 ("Does California property tax go up every year?",
  "The assessed value can rise by up to 2% a year, or by inflation if that is lower, until the home is sold or newly built on. Voter-approved bond rates can also change from year to year."),
 ("How do I lower my property tax in California?",
  "Claim the $7,000 homeowners' exemption if you live in the home, ask the assessor for a decline-in-value review if local prices have fallen, and if you are 55 or older consider a Proposition 19 transfer when you move."),
 ("What is a supplemental property tax bill?",
  "It is an extra bill sent after you buy a home or finish new construction. It charges tax on the increase in value for the rest of the tax year and is separate from the yearly bill, so it is often not paid through escrow."),
 ("Is California property tax based on purchase price?",
  "Yes. Under Proposition 13 a home is assessed at its purchase price when bought, then that value can rise by at most 2% a year until the next sale or new construction."),
 ("Can I pay California property tax monthly?",
  "Counties bill in two installments, not monthly. Many homeowners pay monthly through a mortgage escrow account, where the lender collects a twelfth of the yearly tax with each payment and pays the county."),
]

def county_table(counties, hl=None):
    rows = ''.join(
        f'<tr><td>{e(c["name"])}</td><td class="n">{usd(c["value"])}</td><td class="n">{usd(c["tax"])}{"+" if c["capped"] else ""}</td><td class="n">{c["rate"]:.2f}%</td></tr>'
        for c in sorted(counties, key=lambda c: c['name']))
    return f'''<div class="tbl tall"><table class="sortable"><thead><tr><th>County</th><th class="n">Median home value</th><th class="n">Median tax paid</th><th class="n">Effective rate</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="note">"+" means the Census reports the median as $10,000 or more, so the real median is higher and the effective rate shown is a minimum.</p>'''

def build_california():
    path = '/california/'
    title = 'California Property Tax Calculator 2026 (All 58 Counties)'
    desc = "California property tax is 1% of assessed value plus local bonds. Estimate your bill, compare all 58 counties' median taxes and see Prop 13 examples."
    items = [('Home', '/'), ('California', None)]
    body = open(os.path.join(ROOT, 'content/california.html')).read().replace('{{COUNTY_TABLE}}', county_table(ca_counties))
    la = next(c for c in ca_counties if c['name'] == 'Los Angeles County')
    cfg = {'mode': 'ca', 'base_rate': 1.0, 'hoe': 7000,
           'counties': {slug(c['name']): {'name': c['name'], 'tax': c['tax'], 'capped': c['capped']} for c in ca_counties}}
    opts = ''.join(f'<option value="{slug(c["name"])}"{" selected" if c is la else ""}>{e(c["name"])}</option>' for c in sorted(ca_counties, key=lambda c: c['name']))
    tool = f'''<section class="tool" aria-label="California property tax calculator"><div class="tool-grid">
<div class="tool-in">
<div class="field"><label for="pt-county">County</label><select id="pt-county">{opts}</select></div>
<div class="field"><label for="pt-value">Assessed value or purchase price</label><div class="money"><span>$</span><input id="pt-value" inputmode="numeric" autocomplete="off" value="{la['value']:,}"></div><div class="hint">For a home you are buying, use the price. For a home you own, use the assessed value on your bill.</div></div>
<label class="check"><input type="checkbox" id="pt-hoe" checked> I live in the home (homeowners' exemption, −$7,000 of value)</label>
<div class="field"><label for="pt-addon">Voter-approved add-on rate, % (from your bill)</label><input id="pt-addon" inputmode="decimal" autocomplete="off" value="0"><div class="hint">Leave at 0 to see the 1% base tax only. Bills list this as bonds or "voted indebtedness".</div></div>
</div>
<div class="tool-out" aria-live="polite">
<p class="out-label">Estimated property tax</p>
<p class="out-big" id="o-big">$0</p><p class="out-sub" id="o-sub"></p>
<dl class="out-rows">
<div><dt>Per month</dt><dd id="o-month"></dd></div>
<div><dt>Each installment (Nov and Feb)</dt><dd id="o-inst"></dd></div>
<div><dt>1% base tax</dt><dd id="o-base"></dd></div>
<div><dt>Voter-approved add-ons</dt><dd id="o-extra"></dd></div>
<div><dt>Homeowners' exemption saves</dt><dd id="o-hoe"></dd></div>
<div><dt id="o-cname">County median bill</dt><dd id="o-county"></dd></div>
</dl>
<p class="out-note">Fixed charges on your bill (such as sewer or lighting fees) are not included. Your county tax collector issues the exact bill.</p>
</div></div></section>
<script type="application/json" id="calc-data">{json.dumps(cfg)}</script>'''
    sources = [
        ('California State Board of Equalization, California Property Tax: An Overview (Publication 29)', 'https://www.boe.ca.gov/proptaxes/pdf/pub29.pdf'),
        ("BOE, Homeowners' Exemption", 'https://boe.ca.gov/proptaxes/homeowners_exemption.htm'),
        ('BOE, Proposition 19 base year value transfers (Publication 801)', 'https://www.boe.ca.gov/pdf/pub801.pdf'),
        ('BOE, Assessment appeals filing periods', 'https://www.boe.ca.gov/proptaxes/assessment-appeals/'),
        ('California taxes.ca.gov, Property tax important dates', 'https://taxes.ca.gov/other-taxes-and-fees/property-tax-function-important-dates/'),
        ('Legislative Analyst’s Office, Understanding California’s Property Taxes', 'https://lao.ca.gov/publications/report/3497'),
        ('Marin County, Property tax penalties and late payments', 'https://www.marincounty.gov/departments/finance/property-tax/property-tax-penalties-late-payments'),
        ('Tax Foundation, Property Taxes by State and County (Census ACS medians)', 'https://taxfoundation.org/data/all/state/property-taxes-by-state-county/'),
    ]
    src = '<section><h2 id="sources">Sources</h2><ul class="sources">' + ''.join(f'<li><a href="{u}" rel="nofollow">{e(t)}</a></li>' for t, u in sources) + '</ul></section>'
    aside = '''<aside class="aside"><div class="box"><h2>On this page</h2><ul>
<li><a href="#how">How it is calculated</a></li><li><a href="#prop13">Proposition 13</a></li><li><a href="#counties">Taxes by county</a></li>
<li><a href="#exemptions">Exemptions</a></li><li><a href="#due-dates">Due dates</a></li><li><a href="#supplemental">Supplemental bills</a></li>
<li><a href="#appeal">Appeals</a></li><li><a href="#faq">FAQs</a></li></ul></div>
<div class="box"><h2>Related</h2><ul><li><a href="/">Property tax calculator for every state</a></li><li><a href="/property-tax-rates-by-state/">Property tax rates by state</a></li><li><a href="/methodology/">How our figures are worked out</a></li></ul></div></aside>'''
    schema = [bc_schema(items), faq_schema(CA_FAQS),
              {"@context": "https://schema.org", "@type": "WebApplication", "name": "California Property Tax Calculator", "url": SITE + path,
               "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
              {"@context": "https://schema.org", "@type": "Article", "headline": title, "dateModified": UPDATED, "author": {"@type": "Person", "name": "Zubary A.", "url": SITE + "/about/"},
               "publisher": {"@type": "Organization", "name": NAME}}]
    page = head(title, desc, path, schema) + HEADER + f'''<main class="wrap">
{crumbs(items)}
<h1>California Property Tax Calculator</h1>
<p class="lede">Estimate your yearly bill under Proposition 13, then compare what homeowners pay in all 58 counties.</p>
{byline()}
{tool}
<div class="layout"><article class="prose">{body}{faq_html(CA_FAQS)}{src}</article>{aside}</div>
</main>''' + FOOTER
    write(path, page)
    return body

# ---------- home ----------
HOME_FAQS = [
 ("How is property tax calculated?", "In most states the bill is the assessed value of the home, minus any exemptions, times the local tax rate. The assessed value may be the market value or a set share of it, depending on the state."),
 ("Which state has the highest property tax?", "New Jersey has the highest typical effective rate, about 2.11% of home value, followed by Illinois at about 2.01%, in Census figures for 2020–2024."),
 ("Which state has the lowest property tax?", "Hawaii has the lowest typical effective rate, about 0.27% of home value, followed by Alabama at about 0.38%."),
 ("What is an effective property tax rate?", "It is the yearly tax as a percentage of the home's market value. It lets you compare places whose assessment rules and rates are set very differently."),
 ("Is this calculator exact?", "No. It uses typical state rates, so it gives a guide figure. Rates differ by county, city and school district, and exemptions change the result. Your county sets the exact bill."),
 ("Where does the data come from?", "The rates come from Census Bureau American Community Survey data: median property tax paid divided by median home value. Each state page explains that state's own rules from official sources."),
]

def build_home():
    path = '/'
    title = 'Property Tax Calculator 2026 – Estimate Your Bill by State'
    desc = 'US property tax typically runs from 0.27% to 2.11% of home value. Estimate your yearly bill, compare all 50 states and open county calculators.'
    st = sorted(states, key=lambda s: s['state'])
    cfg = {'mode': 'state', 'us_rate': US_MEDIAN_STATE_RATE,
           'states': {slug(s['state']): {'name': s['state'], 'rate': s['rate'], 'rank': s['rank'], 'url': LIVE.get(s['state'])} for s in st}}
    opts = ''.join(f'<option value="{slug(s["state"])}"{" selected" if s["state"]=="California" else ""}>{e(s["state"])}</option>' for s in st)
    tool = f'''<section class="tool" aria-label="Property tax calculator"><div class="tool-grid">
<div class="tool-in">
<div class="field"><label for="pt-state">State</label><select id="pt-state">{opts}</select></div>
<div class="field"><label for="pt-value">Home value</label><div class="money"><span>$</span><input id="pt-value" inputmode="numeric" autocomplete="off" value="400,000"></div><div class="hint">Use the market value or the price you expect to pay.</div></div>
<p class="hint" style="font-size:14px;color:var(--ink-3)">This quick estimate uses each state's typical effective rate. State pages add county figures and the state's own exemptions.</p>
</div>
<div class="tool-out" aria-live="polite">
<p class="out-label">Estimated property tax</p>
<p class="out-big" id="o-big">$0</p><p class="out-sub" id="o-sub"></p>
<dl class="out-rows">
<div><dt>Per month</dt><dd id="o-month"></dd></div>
<div><dt>State effective rate</dt><dd id="o-rate"></dd></div>
<div><dt>State rank (1 = highest)</dt><dd id="o-rank"></dd></div>
<div><dt>At the median state's rate</dt><dd id="o-us"></dd></div>
</dl>
<p class="out-note"><a id="o-link" href="#" style="color:#fff" hidden></a></p>
</div></div></section>
<script type="application/json" id="calc-data">{json.dumps(cfg)}</script>'''
    cards = ''.join(
        (f'<li><a href="{LIVE[s["state"]]}">{e(s["state"])} <span>{s["rate"]:.2f}%</span></a></li>' if s['state'] in LIVE
         else f'<li><a class="soon" href="/property-tax-rates-by-state/#{slug(s["state"])}">{e(s["state"])} <span>{s["rate"]:.2f}%</span></a></li>') for s in st)
    items = [('Home', None)]
    schema = [faq_schema(HOME_FAQS), {"@context": "https://schema.org", "@type": "WebApplication", "name": "Property Tax Calculator", "url": SITE + '/',
              "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
              {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": SITE + '/'}]
    page = head(title, desc, path, schema) + HEADER + f'''<main class="wrap">
<h1 style="margin-top:28px">Property Tax Calculator</h1>
<p class="lede">Estimate what a home will cost in property tax each year, in any state. Typical bills run from about 0.27% of home value in Hawaii to 2.11% in New Jersey.</p>
{byline()}
{tool}
<div class="layout"><article class="prose">
<h2 id="states">Property tax by state</h2>
<p>Typical effective rates from Census data. States with a detailed county calculator are marked in green; the others link to the <a href=\"/property-tax-rates-by-state/\">rates table</a> for now.</p>
<ul class="states">{cards}</ul>
<p class="note">Guide in progress: this page will carry a full explanation of how property tax works across the US before launch.</p>
{faq_html(HOME_FAQS)}
<section><h2 id="sources">Sources</h2><ul class="sources"><li><a href="https://data.census.gov/table/ACSDT5Y2024.B25103" rel="nofollow">US Census Bureau, ACS table B25103: median real estate taxes paid</a></li><li><a href="https://data.census.gov/table/ACSDT5Y2024.B25077" rel="nofollow">US Census Bureau, ACS table B25077: median home value</a></li><li><a href="https://www.lincolninst.edu/publications/other/50-state-property-tax-comparison-study-2025/" rel="nofollow">Lincoln Institute of Land Policy, 50-State Property Tax Comparison Study (taxes paid in 2025)</a></li></ul></section>
</article><aside class="aside"><div class="box"><h2>Detailed calculators</h2><ul>{''.join(f'<li><a href="{u}">{e(n)}</a></li>' for n,u in LIVE.items())}</ul></div></aside></div>
</main>''' + FOOTER
    write(path, page)

# ---------- simple pages ----------
SIMPLE = {
 '/about/': ('About PropertyTaxFigure', 'About PropertyTaxFigure: who writes the US property tax calculators and guides, and how the figures are checked.', 'About PropertyTaxFigure', f'''
<p>PropertyTaxFigure helps US homeowners and buyers estimate property tax before the bill arrives. Each state page explains that state's own rules and links to the official sources they come from.</p>
<h2>Editor</h2><p>The site is edited by Zubary A., who studies business and finance. Every page lists the date it was last reviewed and the sources used.</p>
<h2>How the figures are checked</h2><p>County and state figures come from the Census Bureau's American Community Survey. Rules, rates and deadlines come from state revenue departments, state boards and county assessors. See the <a href="/methodology/">methodology</a> for details.</p>
<h2>Corrections</h2><p>If you spot an error, please tell us through the <a href="/contact/">contact page</a>. We check and correct pages promptly.</p>'''),
 '/contact/': ('Contact PropertyTaxFigure', 'Contact the PropertyTaxFigure editor about corrections, data questions or feedback on the property tax calculators.', 'Contact', '''
<p>Email <a href="mailto:hello@propertytaxfigure.com">hello@propertytaxfigure.com</a>. We read every message and usually reply within a few working days.</p>
<p>We cannot give advice on your own tax bill or appeal. For that, contact your county assessor or tax collector, or a licensed professional.</p>'''),
 '/methodology/': ('How We Calculate Property Tax Estimates', 'How PropertyTaxFigure works out effective rates and bill estimates from Census data and official state rules, and the limits of each figure.', 'Methodology', f'''
<p>Our county figures use two Census Bureau American Community Survey (ACS) tables: median real estate taxes paid (B25103) and median value of owner-occupied homes (B25077). The current figures are the {DATA_NOTE}.</p>
<h2>Effective rate</h2><p>County effective rate = median real estate taxes paid ÷ median home value × 100. This is a guide to typical bills. It is not a statutory rate, and it is lower than the rate a recent buyer pays in states that limit assessment increases, such as California.</p>
<h2>State rates</h2><p>State effective rates use the same method with state medians. Other publishers, such as the Tax Foundation, use other methods, so their state figures can differ from ours by a few tenths of a percentage point.</p>
<h2>State calculators</h2><p>Each state calculator applies that state's own rules, such as California's 1% base rate under Proposition 13 and its $7,000 homeowners' exemption, taken from official state and county sources listed on the page.</p>
<h2>Limits</h2><p>Census medians lag by one to two years, and the Census reports very high medians as "$10,000 or more". Local rates, fixed charges and exemptions differ by address. Your county issues the exact bill.</p>
<h2>Updates</h2><p>We refresh figures when the Census Bureau publishes new five-year estimates each December, and check state rules at least once a year.</p>'''),
 '/privacy/': ('Privacy Policy', 'How PropertyTaxFigure handles data, cookies and Google AdSense advertising, and the choices you have.', 'Privacy policy', '''
<p>Last updated December 13, 2026.</p>
<h2>What we collect</h2><p>The calculators run in your browser. The numbers you enter are not sent to us or stored.</p>
<h2>Advertising and cookies</h2><p>We use Google AdSense to show ads. Google and its partners may use cookies to show ads based on your visits to this and other sites. Visitors in the European Economic Area, the UK and Switzerland see Google's consent message and can change their choice at any time through the "Privacy choices" link in the footer. You can also manage personalised ads in <a href="https://adssettings.google.com" rel="nofollow">Google's Ad Settings</a>. Learn more in <a href="https://policies.google.com/technologies/partner-sites" rel="nofollow">how Google uses information from sites that use its services</a>.</p>
<h2>US state privacy rights</h2><p>Residents of some US states, including California, have rights over personal information used for advertising. To exercise them, use Google's ad controls above or contact us.</p>
<h2>Contact</h2><p>Questions about privacy: <a href="mailto:hello@propertytaxfigure.com">hello@propertytaxfigure.com</a>.</p>'''),
 '/terms/': ('Terms of Use', 'Terms for using PropertyTaxFigure calculators and guides.', 'Terms of use', '''
<p>By using this site you agree to these terms. The calculators and guides are provided free for general information. We work to keep them accurate, but we do not guarantee that any figure is complete or current, and we are not liable for decisions made using them.</p>
<p>You may link to any page. Please do not copy the content in bulk. These terms may change; the date on the privacy policy shows the latest update.</p>'''),
 '/disclaimer/': ('Disclaimer', 'PropertyTaxFigure provides general property tax information and estimates, not tax, legal or financial advice.', 'Disclaimer', '''
<p>The estimates on this site are for general information only. They are not tax, legal or financial advice. Property tax is set locally, and your actual bill depends on your assessed value, local rates, fixed charges and the exemptions you qualify for.</p>
<p>Always check your figures with your county assessor or tax collector, or a licensed professional, before making a decision.</p>'''),
}

def build_simple():
    for path, (title, desc, h1, body) in SIMPLE.items():
        items = [('Home', '/'), (h1, None)]
        page = head(title, desc, path, [bc_schema(items)]) + HEADER + f'<main class="wrap measure">{crumbs(items)}<h1>{e(h1)}</h1><div class="prose">{body}</div></main>' + FOOTER
        write(path, page)
    write('/404.html', head('Page not found', 'Page not found.', '/404.html', []) + HEADER + '<main class="wrap measure"><h1 style="margin-top:28px">Page not found</h1><p>Try the <a href="/">property tax calculator</a>.</p></main>' + FOOTER)

def build_extras(paths):
    shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(DIST, 'assets'))
    open(os.path.join(DIST, 'favicon.svg'), 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 26 26"><rect x="1" y="1" width="24" height="24" rx="5" fill="#1f4a3f"/><path d="M6 13.5 13 7l7 6.5V20H6z" fill="none" stroke="#e9dcc0" stroke-width="1.6" stroke-linejoin="round"/><path d="M10.5 20v-4.5h5V20" fill="none" stroke="#a07a35" stroke-width="1.6"/></svg>')
    open(os.path.join(DIST, 'ads.txt'), 'w').write('google.com, pub-9418029122617080, DIRECT, f08c47fec0942fa0\n')
    open(os.path.join(DIST, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    urls = ''.join(f'<url><loc>{SITE}{p}</loc><lastmod>{UPDATED}</lastmod></url>' for p in paths)
    open(os.path.join(DIST, 'sitemap.xml'), 'w').write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')

if __name__ == '__main__':
    if os.path.exists(DIST): shutil.rmtree(DIST)
    os.makedirs(DIST)
    from pages_rates import build_rates
    from pages_state import build_state
    from state_texas import TEXAS
    from state_florida import FLORIDA
    from state_new_york import NEW_YORK
    from state_michigan import MICHIGAN
    from state_illinois import ILLINOIS
    from state_new_jersey import NEW_JERSEY
    from state_ohio import OHIO
    build_home(); build_california(); build_rates(); build_simple()
    for S in (TEXAS, FLORIDA, NEW_YORK, MICHIGAN, ILLINOIS, NEW_JERSEY, OHIO): build_state(S)
    build_extras(['/', RATES_URL] + list(LIVE.values()) + list(SIMPLE.keys()))
    print('built', sum(len(f) for _, _, f in os.walk(DIST)), 'files')
