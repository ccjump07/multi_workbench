#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 生成 运营数据.html：保留确认版 CSS/总览/板块二/板块五，仅重算 总览卡片 + 板块一/三/四
# 数据：ops_{Y}{MM}.json(目标月) + ops_{PREVY}{PREVM}.json(上月基线，缺则回退 ops_7m.json)
# 不再写死任何月份：目标月/Y/M、上月/PREV_M、天数/折算因子全部动态。
# 支持 --y/--m 指定目标月（数据看板按月统计时传上月整月）；不传则当前月（过程管理/全量）。
import json, os, re, calendar, argparse
import sys
sys.path.insert(0, "/Users/cc/Desktop/SKILL/pipeline")
import dates

ap = argparse.ArgumentParser()
ap.add_argument("--y", type=int, help="目标年（默认当前月）")
ap.add_argument("--m", type=int, help="目标月（默认当前月）")
ARGS = ap.parse_args()
if ARGS.y and ARGS.m:
    Y, M, MM = ARGS.y, ARGS.m, f"{ARGS.m:02d}"
else:
    Y, M, MM = dates.Y, dates.M, dates.MM

# 上月（真实对比基准）
if M == 1:
    PY, PM, PMM = Y - 1, 12, "12"
else:
    PY, PM, PMM = Y, M - 1, f"{M - 1:02d}"

# 是否当前月：当前月=截至昨天(MTD)，历史月=整月(FAC=1 无折算)
IS_CURRENT = (Y == dates.Y and M == dates.M)
month_days = calendar.monthrange(Y, M)[1]
if IS_CURRENT:
    elapsed = dates.YESTERDAY.day
    FAC = month_days / elapsed
else:
    elapsed = month_days
    FAC = 1.0
DAYS = elapsed

RAW = "/Users/cc/Desktop/SKILL/pipeline/raw"
SRC = "/Users/cc/Desktop/多站点工作台/运营数据.html"
OUT = SRC

cur_path = os.path.join(RAW, f"ops_{Y}{MM}.json")
prev_path = os.path.join(RAW, f"ops_{PY}{PMM}.json")
if not os.path.exists(cur_path):
    raise SystemExit(f"缺少目标月运营数据: {cur_path}（请先运行 fetch_dashboard.py --y {Y} --m {M}）")
ops8 = json.load(open(cur_path))
if os.path.exists(prev_path):
    ops7 = json.load(open(prev_path))
    PREV_LABEL = f"{PY}年{PM}月"
else:
    fb = os.path.join(RAW, "ops_7m.json")
    if os.path.exists(fb) and IS_CURRENT and PM == 7:
        ops7 = json.load(open(fb)); PREV_LABEL = "7月(回退)"
    else:
        raise SystemExit(f"缺少上月基线: {prev_path}（数据看板请先运行 fetch_dashboard.py --y {PY} --m {PM} 拉取上月）")

ORDER = ["凤阳", "桐城", "忻州", "界首", "涡阳", "怀远", "固镇"]

def f(n): return f"{n:,}" if isinstance(n, (int, float)) else "-"
def pct(a, b):
    if not b: return 0
    return round((a - b) / b * 100)

# 上月基线（全月口径）
def _prev_single(site, key, fallback=None):
    """取上月单月值：优先 ops7 的「_单月」字段，缺则回退 YTD 差值/固定值"""
    v = (ops7.get(site, {}) or {}).get(key)
    return v if v is not None else fallback
# 上月新增简历单月：优先 新增简历_单月；当前月且上月=7月时回退确认值
JUL_NEWRES_FALLBACK = {"凤阳": 1425, "桐城": 933, "忻州": 1359, "界首": 1291, "涡阳": 1040, "怀远": 1192, "固镇": 939}
prev_newres = {s: (ops7.get(s, {}).get("新增简历_单月")) for s in ORDER}
if IS_CURRENT and PM == 7 and all(v is None for v in prev_newres.values()):
    prev_newres = dict(JUL_NEWRES_FALLBACK)
JUL = {
    "投递量":    {s: (ops7.get(s, {}) or {}).get("投递量", 0) for s in ORDER},
    "个人登录UV":{s: (ops7.get(s, {}) or {}).get("个人登录UV", 0) for s in ORDER},
    "企业登录UV":{s: (ops7.get(s, {}) or {}).get("企业登录UV", 0) for s in ORDER},
    "新增简历":  {s: (prev_newres.get(s) or 0) for s in ORDER},
}
# 目标月本月新增简历 = 单月注册数（直接取，无需 YTD 差值）
def _cur_new(site):
    v = (ops8.get(site, {}) or {}).get("新增简历_单月")
    if v is not None:
        return v
    # 回退：YTD 差值（若单月字段缺失）
    return (ops8.get(site, {}).get("新增简历") or 0) - (ops7.get(site, {}).get("新增简历") or 0)
aug_n = {s: _cur_new(s) for s in ORDER}

HEAD = ('<tr><th style="width:130px">指标</th>'
        '<th>凤阳 <span class="stage s-mature" style="font-size:10px;">成熟</span></th>'
        '<th>桐城 <span style="font-size:10px;background:#d1fae5;color:#15803d;padding:2px 6px;border-radius:10px;">对比</span></th>'
        '<th>忻州 <span class="stage s-bottleneck" style="font-size:10px;">瓶颈</span></th>'
        '<th>界首 <span class="stage s-grow" style="font-size:10px;">成长</span></th>'
        '<th>涡阳 <span style="font-size:10px;background:#d1fae5;color:#15803d;padding:2px 6px;border-radius:10px;">对比</span></th>'
        '<th>怀远 <span class="stage s-cold" style="font-size:10px;">冷启动</span></th>'
        '<th>固镇 <span class="stage s-cold" style="font-size:10px;">冷启动</span></th></tr>')

def gen_panel1():
    aug_d = {s: ops8[s]["投递量"] for s in ORDER}
    aug_p = {s: ops8[s]["个人登录UV"] for s in ORDER}
    aug_e = {s: ops8[s]["企业登录UV"] for s in ORDER}
    j_d, j_p, j_e = JUL["投递量"], JUL["个人登录UV"], JUL["企业登录UV"]
    ext_d = {s: round(aug_d[s]*FAC) for s in ORDER}
    ext_p = {s: round(aug_p[s]*FAC) for s in ORDER}
    ext_e = {s: round(aug_e[s]*FAC) for s in ORDER}
    p_d = {s: pct(aug_d[s], j_d[s]) for s in ORDER}
    p_p = {s: pct(aug_p[s], j_p[s]) for s in ORDER}
    p_e = {s: pct(aug_e[s], j_e[s]) for s in ORDER}
    dmin, dmax = min(p_d.values()), max(p_d.values())
    worst = max(ORDER, key=lambda s: p_d[s])
    def row(label, aug, jul, ext, p):
        cells = "".join(
            (f'<td class="ok" style="font-weight:700;font-size:15px;">{f(aug[s])}</td>' if s==ORDER[0]
             else f'<td style="font-weight:700;font-size:15px;">{f(aug[s])}</td>') for s in ORDER)
        jcells = "".join(f'<td style="color:#6b7585;font-size:12px;">{f(jul[s])}</td>' for s in ORDER)
        ecells = "".join(f'<td class="warn" style="font-size:12px;">~{f(ext[s])}（{p[s]:+}%）</td>' for s in ORDER)
        return (f'<tr><td style="font-weight:600;">{label}（{M}/1-{DAYS}）</td>{cells}</tr>'
                f'<tr style="background:#fafbfc;"><td style="color:#6b7585;font-size:12px;">{PREV_LABEL}全月{label}</td>{jcells}</tr>'
                f'<tr style="background:#fafbfc;"><td style="color:#6b7585;font-size:12px;">{M}月折算（÷{DAYS}×{month_days}）</td>{ecells}</tr>')
    rows = (row("投递量", aug_d, j_d, ext_d, p_d)
            + row("个人登录UV", aug_p, j_p, ext_p, p_p)
            + row("企业登录UV", aug_e, j_e, ext_e, p_e))
    per_cap = round(aug_d["怀远"]/max(1,ops8["怀远"]["职位数"]),2)
    concl = (f'<strong>1. 七站投递量全线下滑{dmin}%-{dmax}%</strong>，不是单一站问题，是系统性问题。{worst}降幅最大（{p_d[worst]}%）。<br>'
             f'<strong>2. 桐城最健康</strong>：投递{f(aug_d["桐城"])}+企业登录{f(aug_e["桐城"])}，B端活跃度七站最高，降幅最小（{p_d["桐城"]}%）。<br>'
             f'<strong>3. 凤阳C端流量最大</strong>（个人登录{f(aug_p["凤阳"])}），但企业登录只有{aug_e["凤阳"]}，B端运营不如桐城。<br>'
             f'<strong>4. 怀远/固镇体量小</strong>（投递量仅{f(aug_d["怀远"])}/{f(aug_d["固镇"])}），但降幅达{p_d["怀远"]}%/{p_d["固镇"]}%，冷启动站更脆弱。<br>'
             f'<strong>5. 人均投递怀远最低（{per_cap}）</strong>——人来了但投不出去，职位供给严重不足。')
    return f'''        <div class="panel" style="margin-bottom:24px;">
          <div class="panel-head">板块一 · 运营流量对比 <span class="pill">dashboard/apply API · {M}/1-{DAYS}</span></div>
          <table>
            <thead>{HEAD}</thead>
            <tbody>{rows}</tbody>
          </table>
          <div style="background:#eff6ff;border-left:4px solid #2563eb;padding:14px 18px;border-radius:0 10px 10px 0;margin:12px 18px 18px;">
            <div style="font-size:13px;font-weight:600;color:#2563eb;margin-bottom:6px;">结论</div>
            <div style="font-size:13px;color:#374151;line-height:1.7;">{concl}</div>
          </div>
        </div>'''

def gen_panel3():
    aug_a = {s: ops8[s]["活跃简历"] for s in ORDER}
    aug_aud = {s: ops8[s]["已审核本月"] for s in ORDER}
    j_n = JUL["新增简历"]
    p_n = {s: pct(aug_n[s], j_n[s]) for s in ORDER}
    dmin, dmax = min(p_n.values()), max(p_n.values())
    worst = max(ORDER, key=lambda s: p_n[s])
    ratio = {s: round(aug_n[s]/max(1,aug_a[s])*100,1) for s in ORDER}
    tot_n = sum(aug_n.values()); tot_a = sum(aug_a.values()); tot_aud = sum(aug_aud.values())
    avg_ratio = round(tot_n/max(1,tot_a)*100,1)
    rows = ""
    rows += "<tr><td style=\"font-weight:600;\">新增简历</td>" + "".join(
        f'<td style="font-weight:700;">{f(aug_n[s2])}<span style="font-size:11px;color:#6b7585;display:block;">{PREV_LABEL}{f(j_n[s2])}</span></td>' for s2 in ORDER) + "</tr>"
    rows += "<tr style=\"background:#fafbfc;\"><td style=\"color:#6b7585;font-size:12px;\">环比{PREV_LABEL}</td>" + "".join(
        f'<td class="warn" style="font-size:12px;">{p_n[s2]:+}%（{f(aug_n[s2])} vs {f(j_n[s2])}）</td>' for s2 in ORDER) + "</tr>"
    rows += "<tr><td style=\"font-weight:600;\">活跃简历</td>" + "".join(
        (f'<td class="ok" style="font-weight:700;">{f(aug_a[s2])}</td>' if s2==ORDER[0] else f'<td>{f(aug_a[s2])}</td>') for s2 in ORDER) + "</tr>"
    rows += "<tr><td style=\"font-weight:600;\">已审核简历</td>" + "".join(
        f'<td>{f(aug_aud[s2])}<span style="font-size:11px;color:#6b7585;display:block;">通过率{round(aug_aud[s2]/max(1,aug_n[s2])*100,1)}%</span></td>' for s2 in ORDER) + "</tr>"
    rows += "<tr><td style=\"font-weight:600;\">新增/活跃比</td>" + "".join(
        f'<td class="warn">{ratio[s2]}%</td>' for s2 in ORDER) + "</tr>"
    rows += (f'<tr style="background:#fafbfc;"><td style="color:#6b7585;font-size:12px;">七站合计</td>'
             f'<td colspan="7" style="font-weight:600;font-size:13px;text-align:left;">新增 <span class="warn">{f(tot_n)}</span> '
             f'&nbsp;|&nbsp; 活跃 <span class="ok">{f(tot_a)}</span> &nbsp;|&nbsp; 已审核 <span style="color:#2563eb;font-weight:600;">{f(tot_aud)}</span> '
             f'&nbsp;|&nbsp; 平均新增/活跃比 <span class="warn">{avg_ratio}%</span>（健康值应&gt;15%）</td></tr>')
    r_h = ratio["怀远"]; r_g = ratio["固镇"]
    concl = (f'<strong>1. 七站新增简历全线下降{dmin}%-{dmax}%</strong>，没有任何一站幸免，是系统性问题。{worst}降幅最深（{p_n[worst]}%）。<br>'
             f'<strong>2. 七站活跃简历基本持平</strong>——老用户在撑，但新血断供，下月活跃也会掉。<br>'
             f'<strong>3. 怀远/固镇新增/活跃比异常</strong>：怀远{r_h}%、固镇{r_g}——冷启动站简历库本就薄弱，新血一断更严重。<br>'
             f'<strong>4. 已审核率七站分化</strong>——通过率跨站差异大，低通过率站（如凤阳）需排查审核标准/机器人刷量。')
    return f'''        <div class="panel" style="margin-bottom:24px;">
          <div class="panel-head">板块三 · C端供给对比（简历库实筛） <span class="pill">后台简历库实筛 · {M}/1-{DAYS}</span></div>
          <table>
            <thead>{HEAD}</thead>
            <tbody>{rows}</tbody>
          </table>
          <div style="background:#eff6ff;border-left:4px solid #2563eb;padding:14px 18px;border-radius:0 10px 10px 0;margin:12px 18px 18px;">
            <div style="font-size:13px;font-weight:600;color:#2563eb;margin-bottom:6px;">结论</div>
            <div style="font-size:13px;color:#374151;line-height:1.7;">{concl}</div>
          </div>
        </div>'''

def gen_panel4():
    aug_d = {s: ops8[s]["投递量"] for s in ORDER}
    aug_p = {s: ops8[s]["个人登录UV"] for s in ORDER}
    aug_e = {s: ops8[s]["企业登录UV"] for s in ORDER}
    j_d, j_p, j_e, j_n = JUL["投递量"], JUL["个人登录UV"], JUL["企业登录UV"], JUL["新增简历"]
    ext_d = {s: round(aug_d[s]*FAC) for s in ORDER}
    ext_p = {s: round(aug_p[s]*FAC) for s in ORDER}
    ext_e = {s: round(aug_e[s]*FAC) for s in ORDER}
    p_d = {s: pct(ext_d[s], j_d[s]) for s in ORDER}
    p_n = {s: pct(aug_n[s], j_n[s]) for s in ORDER}
    tot_jd=sum(j_d.values()); tot_ad=sum(aug_d.values()); tot_ed=round(tot_ad*FAC)
    tot_jp=sum(j_p.values()); tot_ap=sum(aug_p.values())
    tot_je=sum(j_e.values()); tot_ae=sum(aug_e.values())
    tot_jn=sum(j_n.values()); tot_an=sum(aug_n.values())
    def tr(s):
        return (f'<tr><td style="font-weight:600;">{s}</td><td>{f(j_d[s])}</td><td>{f(aug_d[s])}</td><td>~{f(ext_d[s])}</td>'
                f'<td class="warn">{p_d[s]:+}%</td><td>{f(j_p[s])}</td><td>{f(aug_p[s])}</td><td>{f(j_e[s])}</td><td>{f(aug_e[s])}</td>'
                f'<td>{f(j_n[s])}</td><td>{f(aug_n[s])}</td><td class="warn">{p_n[s]:+}%</td></tr>')
    rows = "".join(tr(s) for s in ORDER)
    rows += (f'<tr style="background:#fafbfc;font-weight:700;"><td>七站合计</td><td>{f(tot_jd)}</td><td>{f(tot_ad)}</td><td>~{f(tot_ed)}</td>'
             f'<td class="warn">{pct(tot_ed,tot_jd):+}%</td><td>{f(tot_jp)}</td><td>{f(tot_ap)}</td><td>{f(tot_je)}</td><td>{f(tot_ae)}</td>'
             f'<td>{f(tot_jn)}</td><td>{f(tot_an)}</td><td class="warn">{pct(tot_an,tot_jn):+}%</td></tr>')
    worst = min(ORDER, key=lambda s: p_d[s])
    concl = (f'<strong>1. 投递量全线下滑{abs(max(p_d.values()))}%-{abs(min(p_d.values()))}%</strong>——系统性问题。季节性因素（暑期求职者减少）？还是职位供给普遍不够？<br>'
             f'<strong>2. 新增简历断崖最深（合计{pct(tot_an,tot_jn):+}%）</strong>——比投递量下滑更严重，新血问题比活跃度问题更紧迫。<br>'
             f'<strong>3. {worst}降幅最大（投递{p_d[worst]}%）</strong>——冷启动站最脆弱，B端拓客要优先。<br>'
             f'<strong>4. 桐城降幅最小（投递{p_d["桐城"]}%）且企业登录逆势最高（{f(aug_e["桐城"])}）</strong>——B端运营做得好，值得其他站学习。')
    return f'''        <div class="panel" style="margin-bottom:24px;">
          <div class="panel-head">板块四 · {PREV_LABEL} vs {M}月趋势对照 <span class="pill">月度对照 · 全量数据</span></div>
          <table>
            <thead><tr><th>站点</th><th>{PREV_LABEL}投递量</th><th>{M}月投递量<span style="font-size:10px;font-weight:400;">(1-{DAYS}日)</span></th><th>{M}月折算<span style="font-size:10px;font-weight:400;">(全月)</span></th><th>环比</th><th>{PREV_LABEL}个人登录</th><th>{M}月个人登录<span style="font-size:10px;font-weight:400;">(1-{DAYS}日)</span></th><th>{PREV_LABEL}企业登录</th><th>{M}月企业登录<span style="font-size:10px;font-weight:400;">(1-{DAYS}日)</span></th><th>{PREV_LABEL}新增简历</th><th>{M}月新增简历<span style="font-size:10px;font-weight:400;">(1-{DAYS}日)</span></th><th>新增环比</th></tr></thead>
            <tbody>{rows}</tbody>
          </table>
          <div style="background:#eff6ff;border-left:4px solid #2563eb;padding:14px 18px;border-radius:0 10px 10px 0;margin:12px 18px 18px;">
            <div style="font-size:13px;font-weight:600;color:#2563eb;margin-bottom:6px;">结论</div>
            <div style="font-size:13px;color:#374151;line-height:1.7;">{concl}</div>
          </div>
        </div>'''

html = open(SRC, encoding="utf-8").read()

def replace_block(html, head, new_block):
    pat = re.compile(r'(<!-- ' + re.escape(head) + r'[\s\S]*?)(?=<!-- 板块|        <div class="note")', re.M)
    return pat.sub(lambda m: new_block, html, count=1)

html = replace_block(html, "板块一：运营流量对比", "<!-- 板块一：运营流量对比 -->\n" + gen_panel1())
html = replace_block(html, "板块三：C端供给对比", "<!-- 板块三：C端供给对比 -->\n" + gen_panel3())
html = replace_block(html, "板块四：7月 vs 8月趋势对照", "<!-- 板块四：7月 vs 8月趋势对照 -->\n" + gen_panel4())

COLORS = {'凤阳':'#e0483e','桐城':'#2f6fed','忻州':'#f59e0b','界首':'#7b54d4','涡阳':'#1a9c5b','怀远':'#0ea5e9','固镇':'#d97706'}
def _bars(values):
    mx = max(values.values()); out = ""
    for s in ORDER:
        v = values[s]; h = max(3, round(v/mx*48))
        out += (f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;">'
                f'<div style="font-size:10px;font-weight:700;color:#1f2329;margin-bottom:2px;white-space:nowrap;">{f(v)}</div>'
                f'<div style="width:55%;height:{h}px;background:{COLORS[s]};border-radius:3px 3px 0 0;" title="{s} {f(v)}"></div>'
                f'<div style="font-size:10px;color:#8a93a2;margin-top:3px;">{s}</div></div>')
    return out
def card_block(anchor, label, date, total, pctnum, values, tag, hint):
    return (f'            <!-- {anchor} -->\n'
            f'            <div style="display:flex;align-items:center;gap:16px;padding:14px 0;border-bottom:1px solid #eef0f3;">\n'
            f'              <div style="width:110px;flex-shrink:0;">\n'
            f'                <div style="font-size:13px;font-weight:600;color:#1f2329;">{label}</div>\n'
            f'                <div style="font-size:11px;color:#8a93a2;">{date}</div>\n'
            f'              </div>\n'
            f'              <div style="width:120px;flex-shrink:0;text-align:center;">\n'
            f'                <div style="font-size:22px;font-weight:700;color:#1f2329;">{f(total)}</div>\n'
            f'                <div style="font-size:12px;color:#e0483e;font-weight:700;">↓ {pctnum:+}%</div>\n'
            f'              </div>\n'
            f'              <div style="flex:1;">\n'
            f'                <div style="display:flex;gap:4px;align-items:flex-end;height:78px;">\n'
            f'                  {_bars(values)}\n'
            f'                </div>\n'
            f'              </div>\n'
            f'              <div style="width:150px;flex-shrink:0;">\n'
            f'                <span style="display:inline-block;background:#fdeee9;color:#e0483e;font-size:11px;font-weight:600;padding:3px 10px;border-radius:10px;">{tag}</span>\n'
            f'                <div style="font-size:11px;color:#8a93a2;margin-top:4px;">{hint}</div>\n'
            f'              </div>\n'
            f'            </div>')

tot_ad = sum(ops8[s]["投递量"] for s in ORDER); tot_jd = sum(JUL["投递量"].values())
tot_ed = round(tot_ad * FAC)
p_deliver = pct(tot_ed, tot_jd)
tot_n = sum(aug_n.values()); tot_jn = sum(JUL["新增简历"].values())
p_newres = pct(tot_n, tot_jn)

html = html.replace('全线 <span style="color:#ff6b6b;font-weight:700;">-29%</span>',
                    f'全线 <span style="color:#ff6b6b;font-weight:700;">{p_deliver:+}%</span>')
html = html.replace('新增简历 <span style="color:#ff6b6b;font-weight:700;">-64%</span>',
                    f'新增简历 <span style="color:#ff6b6b;font-weight:700;">{p_newres:+}%</span>')
html = html.replace("2026年8月1日 – 8月20日（流量数据截至8/19）",
                    f"2026年{M}月1日 – {M}月{DAYS}日（流量数据截至{M}/{DAYS}）")
html = html.replace("dashboard/total API（8/1-8/19）", f"dashboard/apply API（{M}/1-{DAYS}）")
html = html.replace("8月折算 = 8/1-19实际值 ÷ 19 × 31", f"{M}月折算 = {M}/1-{DAYS}实际值 ÷ {DAYS} × {month_days}")
html = re.sub(r'(<!-- 指标1：投递量[\s\S]*?)(?=<!-- 指标2)',
              card_block("指标1：投递量", "投递量", f"{M}/1-{DAYS}", tot_ad, p_deliver,
                         {s: ops8[s]["投递量"] for s in ORDER}, "危险 · 全线↓", "→ 查职位供给 &amp; 季节性") + "\n",
              html, count=1)
html = re.sub(r'(<!-- 指标2：新增简历[\s\S]*?)(?=<!-- 指标3)',
              card_block("指标2：新增简历", "新增简历", f"{M}/1-{DAYS}", tot_n, p_newres,
                         aug_n, "危险 · 断崖", "→ 查社群拉新链路") + "\n",
              html, count=1)

open(OUT, "w", encoding="utf-8").write(html)
print(f"✅ 运营数据.html 已重算 总览+板块一/三/四（{M}/1-{DAYS}，折算因子 {FAC:.3f}）")
print("七站当月投递量:", {s: ops8[s]["投递量"] for s in ORDER})
print("投递合计(实际/折算/环比):", tot_ad, tot_ed, f"{p_deliver:+}%")
print("七站当月新增简历(本月,YTD差):", aug_n, " 合计/环比:", tot_n, f"{p_newres:+}%")
