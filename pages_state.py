"""Generic state page: county calculator + long guide + county table + FAQs + sources.
Each state is a dict in STATES (see state_*.py files)."""
from build import *  # noqa: F401,F403


def county_table_gen(counties):
    rows = ''.join(
        f'<tr><td>{e(c["name"])}</td><td class="n">{usd(c["value"])}</td><td class="n">{usd(c["tax"])}{"+" if c["capped"] else ""}</td><td class="n">{c["rate"]:.2f}%</td></tr>'
        for c in sorted(counties, key=lambda c: c['name']))
    return (f'<div class="tbl tall"><table class="sortable"><thead><tr><th>County</th><th class="n">Median home value</th><th class="n">Median tax paid</th>'
            f'<th class="n">Effective rate</th></tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="note">"+" means the Census reports the median as $10,000 or more, so the effective rate shown is a minimum. Counties without a published median are left out.</p>')


def county_summary(counties):
    """Facts used in guide text: highest/lowest rate and bill."""
    hi = max(counties, key=lambda c: c['rate']); lo = min(counties, key=lambda c: c['rate'])
    hb = max(counties, key=lambda c: c['tax']); lb = min(counties, key=lambda c: c['tax'])
    return hi, lo, hb, lb


def build_state(S):
    name = S['name']; path = f'/{slug(name)}/'
    counties = load_counties(name)
    st = next(x for x in states if x['state'] == name)
    default = next(c for c in counties if c['name'] == S['default_county'])
    items = [('Home', '/'), (name, None)]
    cfg = {'mode': 'gen', 'rates': S['rates'], 'exemptions': S['exemptions'], 'addons': S.get('addons', []), 'value_factor': S.get('value_factor', 1), 'county_factor': S.get('county_factor', {}),
           'counties': {slug(c['name']): {'name': c['name'], 'rate': c['rate'], 'tax': c['tax'], 'capped': c['capped']} for c in counties}}
    opts = ''.join(f'<option value="{slug(c["name"])}"{" selected" if c is default else ""}>{e(c["name"])}</option>' for c in sorted(counties, key=lambda c: c['name']))
    rate_fields = ''.join(
        f'<div class="field"><label for="rt-{r["id"]}">{e(r["label"])}</label><input id="rt-{r["id"]}" inputmode="decimal" autocomplete="off" placeholder="e.g. {r["placeholder"]}">'
        f'<div class="hint">{e(r["hint"])}</div></div>' for r in S['rates'])
    ex_fields = S.get('extra_fields', '') + ''.join(
        f'<label class="check"><input type="checkbox" id="ex-{x["id"]}"{" checked" if x.get("default") else ""}> {e(x["label"])}</label>' for x in S['exemptions'] if not x.get('auto')) + ''.join(
        f'<label class="check"><input type="checkbox" id="ad-{a["id"]}"> {e(a["label"])}</label>' for a in S.get('addons', []))
    tool = f'''<section class="tool" aria-label="{e(name)} property tax calculator"><div class="tool-grid">
<div class="tool-in">
<div class="field"><label for="pt-county">County</label><select id="pt-county">{opts}</select></div>
<div class="field"><label for="pt-value">{e(S['value_label'])}</label><div class="money"><span>$</span><input id="pt-value" inputmode="numeric" autocomplete="off" value="{S['default_value']:,}"></div><div class="hint">{e(S['value_hint'])}</div></div>
{ex_fields}
<p class="hint" style="font-size:14px;color:var(--ink-2);margin:6px 0 10px"><strong>For your exact bill,</strong> add the rates from your notice or tax bill:</p>
{rate_fields}
</div>
<div class="tool-out" aria-live="polite">
<p class="out-label">Estimated property tax</p>
<p class="out-big" id="o-big">$0</p><p class="out-sub" id="o-sub"></p>
<dl class="out-rows">
<div><dt>Per month</dt><dd id="o-month"></dd></div>
<div id="o-rows" style="display:contents"></div>
<div><dt id="o-cname">County typical estimate</dt><dd id="o-quick"></dd></div>
<div><dt id="o-cmed">County median bill</dt><dd id="o-county"></dd></div>
</dl>
<p class="out-note" id="o-hint">This figure uses the county's typical effective rate from Census data. Enter your rates on the left to apply {e(S['exempt_word'])} and get your own estimate.</p>
<p class="out-note">{e(S['out_note'])}</p>
</div></div></section>
<script type="application/json" id="calc-data">{json.dumps(cfg)}</script>'''
    body = open(os.path.join(ROOT, f'content/{slug(name)}.html')).read().replace('{{COUNTY_TABLE}}', county_table_gen(counties))
    src = '<section><h2 id="sources">Sources</h2><ul class="sources">' + ''.join(f'<li><a href="{u}" rel="nofollow">{e(t)}</a></li>' for t, u in S['sources']) + '</ul></section>'
    aside = ('<aside class="aside"><div class="box"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="{a}">{e(t)}</a></li>' for a, t in S['toc']) + '<li><a href="#faq">FAQs</a></li></ul></div>'
             f'<div class="box"><h2>Related</h2><ul><li><a href="/">Property tax calculator for every state</a></li><li><a href="{RATES_URL}">Property tax rates by state</a></li>'
             + ''.join(f'<li><a href="{u}">{e(n)} calculator</a></li>' for n, u in LIVE.items() if n != name) + '</ul></div></aside>')
    schema = [bc_schema(items), faq_schema(S['faqs']),
              {"@context": "https://schema.org", "@type": "WebApplication", "name": f"{name} Property Tax Calculator", "url": SITE + path,
               "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
              {"@context": "https://schema.org", "@type": "Article", "headline": S['title'], "dateModified": UPDATED,
               "author": {"@type": "Person", "name": "Zubary A.", "url": SITE + "/about/"}, "publisher": {"@type": "Organization", "name": NAME}}]
    page = head(S['title'], S['desc'], path, schema) + HEADER + (
        f'<main class="wrap">{crumbs(items)}<h1>{e(name)} Property Tax Calculator</h1><p class="lede">{e(S["lede"])}</p>{byline()}{tool}'
        f'<div class="layout"><article class="prose">{body}{faq_html(S["faqs"])}{src}</article>{aside}</div></main>') + FOOTER
    write(path, page)
    return counties, st
