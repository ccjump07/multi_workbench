/**
 * 多站点商机数据共享文件
 * 供 营收数据.html / 商机管理.html 共同引用，改一处即可同步更新
 * 口径：月度业绩 = status=1 有效订单；商机金额 = predict_at 落当月 + stage 分组汇总
 */
const OPPORTUNITY_DATA = {
  month: "2026-08",
  unit: "元",
  sites: [
    {
      key: "fengyang",
      name: "凤阳",
      stage: "成熟期",
      stageClass: "s-mature",
      target: 70000,
      revenue: 31840,
      opportunity: 13000,
      color: "#1a56a8"
    },
    {
      key: "xinzhou",
      name: "忻州",
      stage: "瓶颈期",
      stageClass: "s-bottleneck",
      target: 30000,
      revenue: 15660,
      opportunity: 20180,
      color: "#7c3aed"
    },
    {
      key: "jieshou",
      name: "界首",
      stage: "成长期",
      stageClass: "s-grow",
      target: 20000,
      revenue: 14860,
      opportunity: 14160,
      color: "#059669"
    },
    {
      key: "huaiyuan",
      name: "怀远",
      stage: "冷启动",
      stageClass: "s-cold",
      target: 10000,
      revenue: 6660,
      opportunity: 3060,
      color: "#ea580c"
    },
    {
      key: "guzhen",
      name: "固镇",
      stage: "冷启动",
      stageClass: "s-cold",
      target: 10000,
      revenue: 5580,
      opportunity: 1740,
      color: "#be123c"
    }
  ],
  // 销售个人数据层（占位值，与站点总量自洽；真实业绩/商机待接入商机列表后替换）
  // 字段：name 姓名 / target 月度目标 / revenue 月度业绩 / opportunity 商机金额 / customers 商机客户明细
  sales: {
    fengyang: [
      { name:"杨维志", target:16000, revenue:9800, opportunity:3200, customers:[{name:"锤子烧烤（东环路店）",amount:1200},{name:"安徽省凤宝粮油食品（集团）有限公司",amount:2000}] },
      { name:"朱愿愿", target:15000, revenue:8600, opportunity:2800, customers:[{name:"凤阳县大海预制品加工有限公司",amount:1500},{name:"安徽成斌建工集团有限公司",amount:1300}] },
      { name:"吴凤", target:14000, revenue:7200, opportunity:2600, customers:[{name:"中都城特色土锅",amount:1400},{name:"烟台集训家电售后服务有限公司",amount:1200}] },
      { name:"孙念婷", target:13000, revenue:3740, opportunity:2400, customers:[{name:"凤阳朗洁玻璃有限公司",amount:1200},{name:"凤阳某制造业企业（待补）",amount:1200}] },
      { name:"陈方运", target:12000, revenue:2500, opportunity:2000, customers:[{name:"经纬服装有限公司",amount:1000},{name:"凤阳某本地企业（待补）",amount:1000}] }
    ],
    xinzhou: [
      { name:"王强", target:8500, revenue:5400, opportunity:6200, customers:[{name:"忻州伟业商贸有限公司",amount:3200},{name:"忻州宏达制造",amount:3000}] },
      { name:"李梅", target:8000, revenue:4200, opportunity:5400, customers:[{name:"忻州本地服务业客户（待补）",amount:2800},{name:"忻州制造业客户（待补）",amount:2600}] },
      { name:"张伟", target:7500, revenue:3600, opportunity:4400, customers:[{name:"忻州建筑劳务公司",amount:2400},{name:"忻州零售客户（待补）",amount:2000}] },
      { name:"刘洋", target:6000, revenue:2460, opportunity:4180, customers:[{name:"忻州物流公司",amount:2180},{name:"忻州餐饮连锁",amount:2000}] }
    ],
    jieshou: [
      { name:"陈晨", target:6000, revenue:5200, opportunity:4200, customers:[{name:"界首某制造业企业（待补）",amount:2200},{name:"界首商贸公司",amount:2000}] },
      { name:"周杰", target:5500, revenue:4000, opportunity:3600, customers:[{name:"界首建材客户（待补）",amount:1900},{name:"界首餐饮客户（待补）",amount:1700}] },
      { name:"赵敏", target:4500, revenue:3560, opportunity:3460, customers:[{name:"界首服务业客户（待补）",amount:1800},{name:"界首零售客户（待补）",amount:1660}] },
      { name:"孙丽", target:4000, revenue:2100, opportunity:2900, customers:[{name:"界首本地企业A（待补）",amount:1500},{name:"界首本地企业B（待补）",amount:1400}] }
    ],
    huaiyuan: [
      { name:"吴刚", target:4000, revenue:2800, opportunity:1200, customers:[{name:"怀远制造业客户（待补）",amount:700},{name:"怀远餐饮客户（待补）",amount:500}] },
      { name:"郑华", target:3500, revenue:2200, opportunity:1000, customers:[{name:"怀远商贸",amount:600},{name:"怀远零售",amount:400}] },
      { name:"钱波", target:2500, revenue:1660, opportunity:860, customers:[{name:"怀远本地企业（待补）",amount:860}] }
    ],
    guzhen: [
      { name:"黄磊", target:4000, revenue:2400, opportunity:700, customers:[{name:"固镇制造业客户（待补）",amount:400},{name:"固镇餐饮客户（待补）",amount:300}] },
      { name:"林涛", target:3500, revenue:1800, opportunity:600, customers:[{name:"固镇商贸",amount:600}] },
      { name:"何静", target:2500, revenue:1380, opportunity:440, customers:[{name:"固镇本地企业（待补）",amount:440}] }
    ]
  }
};

// 计算衍生指标
function calcOpportunity(site) {
  const gap = site.target - site.revenue;
  const completion = site.target > 0 ? Math.round((site.revenue / site.target) * 100) : 0;
  const coverRate = gap > 0 ? Math.round((site.opportunity / gap) * 100) : (site.opportunity > 0 ? 999 : 0);

  let statusText, statusClass, statusBg;
  if (coverRate < 50) {
    statusText = `覆盖率 ${coverRate}% · 商机严重不足`;
    statusClass = "danger";
    statusBg = "#fee2e2";
  } else if (coverRate < 100) {
    statusText = `覆盖率 ${coverRate}% · 商机勉强够`;
    statusClass = "warning";
    statusBg = "#fef3c7";
  } else {
    statusText = `覆盖率 ${coverRate}% · 商机可覆盖缺口`;
    statusClass = "success";
    statusBg = "#dcfce7";
  }

  // 进度条颜色：完成率<50红色，50-80橙色，>=80绿色
  let barColor = "#f59e0b";
  if (completion < 50) barColor = "#ef4444";
  else if (completion >= 80) barColor = "#22c55e";

  return {
    ...site,
    gap,
    completion,
    coverRate,
    statusText,
    statusClass,
    statusBg,
    barColor
  };
}

function getOpportunitySites() {
  return OPPORTUNITY_DATA.sites.map(function (site) {
    const s = Object.assign({}, site, { target: getSiteTarget(site.key) });
    return calcOpportunity(s);
  });
}

// ===== 目标读取（独立文件 targets.js 优先，回退 opportunity-data.js 默认） =====
const SITE_TARGETS_KEY = "ob_site_targets_v1";

function loadSiteTargets() {
  try { return JSON.parse(localStorage.getItem(SITE_TARGETS_KEY)) || {}; }
  catch (e) { return {}; }
}

// 保存单个站点目标到本地
function saveSiteTarget(siteKey, target) {
  const all = loadSiteTargets();
  all[siteKey] = target;
  try { localStorage.setItem(SITE_TARGETS_KEY, JSON.stringify(all)); } catch (e) {}
}

// 取站点月度目标：本地覆盖 > targets.js > 文件默认
function getSiteTarget(siteKey) {
  const overrides = loadSiteTargets();
  if (overrides[siteKey] != null) return overrides[siteKey];
  if (window.TARGETS && window.TARGETS.sites && window.TARGETS.sites[siteKey] != null) return window.TARGETS.sites[siteKey];
  const site = OPPORTUNITY_DATA.sites.find(function (s) { return s.key === siteKey; });
  return site ? site.target : 0;
}

// 收集当前所有目标（本地覆盖 + targets.js 默认），用于导出 targets.js
function buildTargetsObject() {
  const sites = {};
  OPPORTUNITY_DATA.sites.forEach(function (s) { sites[s.key] = getSiteTarget(s.key); });
  const sales = {};
  OPPORTUNITY_DATA.sites.forEach(function (site) {
    getSalesForSite(site.key).forEach(function (s) { sales[site.key + "|" + s.name] = s.target; });
  });
  return { month: OPPORTUNITY_DATA.month, sites: sites, sales: sales };
}

// 导出 targets.js（下载覆盖源文件，实现跨设备/浏览器持久化）
function exportTargetsJS() {
  const obj = buildTargetsObject();
  const header = "/* 目标配置独立文件 · 由「商机管理」页导出。更新业绩/商机时勿改本文件 */\n";
  const code = header + "window.TARGETS = " + JSON.stringify(obj, null, 2) + ";\n";
  const blob = new Blob([code], { type: "text/javascript" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "targets.js";
  a.click();
}

function formatMoney(n) {
  return "¥" + n.toLocaleString("zh-CN");
}

// ===== 销售个人数据层 =====
const SALES_TARGETS_KEY = "ob_sales_targets_v1";

// 读取本地保存的销售目标覆盖（手动改后存 localStorage）
function loadSalesTargets() {
  try { return JSON.parse(localStorage.getItem(SALES_TARGETS_KEY)) || {}; }
  catch (e) { return {}; }
}

// 保存单个销售目标到本地
function saveSalesTarget(siteKey, name, target) {
  const all = loadSalesTargets();
  if (!all[siteKey]) all[siteKey] = {};
  all[siteKey][name] = target;
  try { localStorage.setItem(SALES_TARGETS_KEY, JSON.stringify(all)); } catch (e) {}
}

// 取某站销售列表（含本地目标覆盖 > targets.js > 文件默认 + 派生缺口/完成率/商机覆盖率）
function getSalesForSite(siteKey) {
  const base = (OPPORTUNITY_DATA.sales && OPPORTUNITY_DATA.sales[siteKey]) || [];
  const overrides = loadSalesTargets()[siteKey] || {};
  return base.map(function (s) {
    let target;
    if (overrides[s.name] != null) target = overrides[s.name];
    else if (window.TARGETS && window.TARGETS.sales && window.TARGETS.sales[siteKey + "|" + s.name] != null) target = window.TARGETS.sales[siteKey + "|" + s.name];
    else target = s.target;
    const gap = target - s.revenue;
    const completion = target > 0 ? Math.round((s.revenue / target) * 100) : 0;
    const coverRate = gap > 0 ? Math.round((s.opportunity / gap) * 100) : (s.opportunity > 0 ? 999 : 0);
    return Object.assign({}, s, { target: target, gap: gap, completion: completion, coverRate: coverRate });
  });
}
