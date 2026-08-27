/**
 * 多站点商机数据共享文件
 * 供 营收数据.html / 商机管理.html 共同引用，改一处即可同步更新
 * 口径：月度业绩 = status=1 有效订单；商机金额 = predict_at 落当月 + stage 分组汇总
 */
const OPPORTUNITY_DATA = {
  "month": "2026-08",
  "unit": "元",
  "sites": [
    {
      "key": "fengyang",
      "name": "凤阳",
      "stage": "成熟期",
      "stageClass": "s-mature",
      "target": 70000,
      "revenue": 26280.0,
      "opportunity": 41760.0,
      "color": "#1a56a8"
    },
    {
      "key": "xinzhou",
      "name": "忻州",
      "stage": "瓶颈期",
      "stageClass": "s-bottleneck",
      "target": 30000,
      "revenue": 7080.0,
      "opportunity": 38460.0,
      "color": "#7c3aed"
    },
    {
      "key": "jieshou",
      "name": "界首",
      "stage": "成长期",
      "stageClass": "s-grow",
      "target": 20000,
      "revenue": 7720.0,
      "opportunity": 36220.0,
      "color": "#059669"
    },
    {
      "key": "huaiyuan",
      "name": "怀远",
      "stage": "冷启动",
      "stageClass": "s-cold",
      "target": 10000,
      "revenue": 1440.0,
      "opportunity": 5360.0,
      "color": "#ea580c"
    },
    {
      "key": "guzhen",
      "name": "固镇",
      "stage": "冷启动",
      "stageClass": "s-cold",
      "target": 10000,
      "revenue": 3840.0,
      "opportunity": 5660.0,
      "color": "#be123c"
    },
    {
      "key": "tongcheng",
      "name": "桐城",
      "stage": "成长期",
      "stageClass": "s-grow",
      "target": 80000,
      "revenue": 23400.0,
      "opportunity": 87000.0,
      "color": "#0ea5e9"
    },
    {
      "key": "guoyang",
      "name": "涡阳",
      "stage": "成长期",
      "stageClass": "s-grow",
      "target": 32646,
      "revenue": 0.0,
      "opportunity": 6360.0,
      "color": "#d97706"
    }
  ],
  "sales": {
    "fengyang": [
      {
        "name": "朱愿愿",
        "target": 14000,
        "revenue": 4080.0,
        "opportunity": 6480.0,
        "customers": [
          {
            "name": "安徽华泰尔环保科技有限公司",
            "amount": 1500.0
          },
          {
            "name": "水邻产后护理中心",
            "amount": 1080.0
          },
          {
            "name": "鑫淼源电商",
            "amount": 1000.0
          },
          {
            "name": "安徽信和电子科技有限公司",
            "amount": 1000.0
          },
          {
            "name": "凤阳县广宇纸箱厂",
            "amount": 600.0
          },
          {
            "name": "蝴蝶工作室",
            "amount": 400.0
          },
          {
            "name": "安徽中和置业有限公司",
            "amount": 300.0
          },
          {
            "name": "小伟餐饮一次性用品零售",
            "amount": 300.0
          }
        ]
      },
      {
        "name": "陈方运",
        "target": 14000,
        "revenue": 0.0,
        "opportunity": 2100.0,
        "customers": [
          {
            "name": "凤阳宏顺涤纶排管科技有限公司",
            "amount": 900.0
          },
          {
            "name": "金明包装",
            "amount": 400.0
          },
          {
            "name": "安徽九十九分中远科技",
            "amount": 400.0
          },
          {
            "name": "王美丽旋转小火锅",
            "amount": 400.0
          }
        ]
      },
      {
        "name": "吴凤",
        "target": 14000,
        "revenue": 3400.0,
        "opportunity": 4380.0,
        "customers": [
          {
            "name": "安徽零界建筑科技有限公司",
            "amount": 1980.0
          },
          {
            "name": "江苏赛一",
            "amount": 900.0
          },
          {
            "name": "凤阳县府城钦瓦台时尚烤肉自助餐厅",
            "amount": 600.0
          },
          {
            "name": "东阳市欣亮日用百货商行",
            "amount": 600.0
          },
          {
            "name": "虾巢香辣虾",
            "amount": 300.0
          }
        ]
      },
      {
        "name": "杨维志",
        "target": 14000,
        "revenue": 16800.0,
        "opportunity": 26800.0,
        "customers": [
          {
            "name": "安徽中体新材料科技有限公司",
            "amount": 3600.0
          },
          {
            "name": "凤阳良欣企业服务有限公司",
            "amount": 3600.0
          },
          {
            "name": "安徽云优途企业服务科技有限公司",
            "amount": 3600.0
          },
          {
            "name": "安徽恒安家居用品有限公司",
            "amount": 2400.0
          },
          {
            "name": "安徽京奥装饰工程有限公司/安徽京奥新材料科技有限公司",
            "amount": 1500.0
          },
          {
            "name": "凤阳县万本玻璃有限责任公司",
            "amount": 1500.0
          },
          {
            "name": "凤阳县芳桦国宸科技有限公司",
            "amount": 1500.0
          },
          {
            "name": "安徽盛华酒业集团有限公司",
            "amount": 1500.0
          }
        ]
      },
      {
        "name": "孙念婷",
        "target": 14000,
        "revenue": 2000.0,
        "opportunity": 2000.0,
        "customers": [
          {
            "name": "古茗奶茶店",
            "amount": 1000.0
          },
          {
            "name": "翡丽雅致窗帘厂",
            "amount": 1000.0
          }
        ]
      }
    ],
    "xinzhou": [
      {
        "name": "徐磊",
        "target": 6000,
        "revenue": 1100.0,
        "opportunity": 6680.0,
        "customers": [
          {
            "name": "山西融铁企业管理有限公司",
            "amount": 3280.0
          },
          {
            "name": "博越教育51速练字",
            "amount": 980.0
          },
          {
            "name": "山西阿拉丁新材料有限公司",
            "amount": 980.0
          },
          {
            "name": "古城铁锅焖面",
            "amount": 580.0
          },
          {
            "name": "康馨体检中心",
            "amount": 580.0
          },
          {
            "name": "忻州市忻府区龙城功夫包餐饮店",
            "amount": 280.0
          }
        ]
      },
      {
        "name": "张浩",
        "target": 6000,
        "revenue": 580.0,
        "opportunity": 5760.0,
        "customers": [
          {
            "name": "忻州漫乐城商业管理有限公司",
            "amount": 1280.0
          },
          {
            "name": "忻州市忻府区乐途马业健身娱乐服务部",
            "amount": 980.0
          },
          {
            "name": "山海聚鲜坊",
            "amount": 980.0
          },
          {
            "name": "山西万家路通材料有限公司",
            "amount": 580.0
          },
          {
            "name": "忻州亿鑫销售服务有限公司",
            "amount": 580.0
          },
          {
            "name": "太原市博冉商贸有限公司忻州分公司",
            "amount": 580.0
          },
          {
            "name": "忻州市万联易达供应链有限公司",
            "amount": 480.0
          },
          {
            "name": "忻州市誉腾装饰工作室",
            "amount": 300.0
          }
        ]
      },
      {
        "name": "王俊",
        "target": 6000,
        "revenue": 0.0,
        "opportunity": 15260.0,
        "customers": [
          {
            "name": "山西民与康人力资源有限公司",
            "amount": 2580.0
          },
          {
            "name": "忻州市忻府区志强照明经销部",
            "amount": 1780.0
          },
          {
            "name": "忻州市忻府区古城醋坊",
            "amount": 1300.0
          },
          {
            "name": "派森造型",
            "amount": 1000.0
          },
          {
            "name": "忻州市忻府区志强照明经销部",
            "amount": 980.0
          },
          {
            "name": "山西普瑞莱斯汽车制造有限公司",
            "amount": 980.0
          },
          {
            "name": "山西忻创科技未来管理有限公司",
            "amount": 580.0
          },
          {
            "name": "永立商贸",
            "amount": 580.0
          }
        ]
      },
      {
        "name": "范蕾",
        "target": 6000,
        "revenue": 4920.0,
        "opportunity": 10280.0,
        "customers": [
          {
            "name": "忻州市橙姨满满家政服务有限公司",
            "amount": 3280.0
          },
          {
            "name": "忻州市忻府区购物五八零商城",
            "amount": 1780.0
          },
          {
            "name": "阳光财产保险股份有限公司忻州中心支公司",
            "amount": 1780.0
          },
          {
            "name": "忻州市忻府区方唐校外托管服务部",
            "amount": 580.0
          },
          {
            "name": "诚洁洗涤店，UCC国际洗衣（荣盛秀荣府店）",
            "amount": 580.0
          },
          {
            "name": "忻州古城温沐瑶池",
            "amount": 480.0
          },
          {
            "name": "山西新中襄耐磨铸锻有限公司",
            "amount": 480.0
          },
          {
            "name": "忻州忻泰医疗器械有限公司",
            "amount": 480.0
          }
        ]
      },
      {
        "name": "赵杨",
        "target": 6000,
        "revenue": 480.0,
        "opportunity": 480.0,
        "customers": [
          {
            "name": "河曲小媳妇粗粮馆",
            "amount": 480.0
          }
        ]
      }
    ],
    "jieshou": [
      {
        "name": "鲁露",
        "target": 5000,
        "revenue": 1200.0,
        "opportunity": 12540.0,
        "customers": [
          {
            "name": "安徽冰源新材料科技有限公司",
            "amount": 1580.0
          },
          {
            "name": "古鲁特烤肉自助餐厅（安徽界首漫乐城店）",
            "amount": 1580.0
          },
          {
            "name": "安徽宝丽森家居科技有限公司",
            "amount": 1200.0
          },
          {
            "name": "孙铁军渔具厂",
            "amount": 980.0
          },
          {
            "name": "中国人民保险集团股份有限公司",
            "amount": 980.0
          },
          {
            "name": "界首汉庭酒店（人民路店）",
            "amount": 980.0
          },
          {
            "name": "熙熙芭比/熙熙baby",
            "amount": 980.0
          },
          {
            "name": "界首市玙田家自助烤肉店",
            "amount": 680.0
          }
        ]
      },
      {
        "name": "潘云",
        "target": 5000,
        "revenue": 1860.0,
        "opportunity": 10060.0,
        "customers": [
          {
            "name": "界首市美豆网络科技有限公司",
            "amount": 980.0
          },
          {
            "name": "界首市牧原厂",
            "amount": 980.0
          },
          {
            "name": "界首农贸市场鱼行",
            "amount": 980.0
          },
          {
            "name": "安徽宇特机械有限公司",
            "amount": 980.0
          },
          {
            "name": "安徽鑫洋机电有限公司",
            "amount": 980.0
          },
          {
            "name": "沈丘县共赢货运有限公司",
            "amount": 900.0
          },
          {
            "name": "鑫住工香墅",
            "amount": 680.0
          },
          {
            "name": "安徽省塑丰新材料科技有限公司",
            "amount": 680.0
          }
        ]
      },
      {
        "name": "佘玉凤",
        "target": 5000,
        "revenue": 3080.0,
        "opportunity": 11060.0,
        "customers": [
          {
            "name": "安徽省冠士达新能源科技有限公司",
            "amount": 1580.0
          },
          {
            "name": "安徽清之蓝塑胶科技有限公司（靳寨乡）",
            "amount": 1500.0
          },
          {
            "name": "界首市百姿文化传媒有限公司/界首市悠然文化传媒有限公司/悠然传媒",
            "amount": 1000.0
          },
          {
            "name": "在线传媒",
            "amount": 980.0
          },
          {
            "name": "安徽颖育精致纺织科技有限公司",
            "amount": 980.0
          },
          {
            "name": "凡美尼布艺//万颖商贸",
            "amount": 980.0
          },
          {
            "name": "界首市统领盛世娱乐有限公司",
            "amount": 980.0
          },
          {
            "name": "界首市博威传媒文化有限公司",
            "amount": 900.0
          }
        ]
      },
      {
        "name": "徐磊",
        "target": 5000,
        "revenue": 1580.0,
        "opportunity": 2560.0,
        "customers": [
          {
            "name": "无图无logo-界首极胜货物运输代理有限公司/韵达快递",
            "amount": 1580.0
          },
          {
            "name": "巴朴火锅（界首店）",
            "amount": 980.0
          }
        ]
      }
    ],
    "huaiyuan": [
      {
        "name": "刘平",
        "target": 10000,
        "revenue": 1440.0,
        "opportunity": 5360.0,
        "customers": [
          {
            "name": "蚌埠水晶酒店餐饮管理有限公司",
            "amount": 1980.0
          },
          {
            "name": "小淘米养发馆",
            "amount": 780.0
          },
          {
            "name": "好乐买生活超市（静心嘉苑）",
            "amount": 780.0
          },
          {
            "name": "怀远凤侠食品机械有限公司",
            "amount": 580.0
          },
          {
            "name": "安徽冠平机械设备科技有限公司",
            "amount": 580.0
          },
          {
            "name": "五毛串串地摊涮锅",
            "amount": 380.0
          },
          {
            "name": "怀远饰品厂（新开 厂名未定）",
            "amount": 280.0
          }
        ]
      }
    ],
    "guzhen": [
      {
        "name": "张雪",
        "target": 10000,
        "revenue": 3840.0,
        "opportunity": 5660.0,
        "customers": [
          {
            "name": "安徽朗诗德科技有限公司",
            "amount": 1980.0
          },
          {
            "name": "蚌埠固镇县凯特斯箱包",
            "amount": 780.0
          },
          {
            "name": "宝城汽修",
            "amount": 780.0
          },
          {
            "name": "固镇喜洋洋托管园",
            "amount": 580.0
          },
          {
            "name": "蚌埠市星之派装饰设计有限公司",
            "amount": 580.0
          },
          {
            "name": "网约车",
            "amount": 580.0
          },
          {
            "name": "多福萌宠乐园",
            "amount": 380.0
          }
        ]
      }
    ],
    "tongcheng": [
      {
        "name": "葛家珊",
        "target": 20000,
        "revenue": 7200.0,
        "opportunity": 31600.0,
        "customers": [
          {
            "name": "桐城市龙眠老壹教育培训学校",
            "amount": 2200.0
          },
          {
            "name": "安徽实日驱动科技有限公司",
            "amount": 2200.0
          },
          {
            "name": "安徽欧派铁艺有限公司/华府铝艺",
            "amount": 2200.0
          },
          {
            "name": "安徽南王容器科技有限公司",
            "amount": 2200.0
          },
          {
            "name": "德庄火锅店",
            "amount": 1500.0
          },
          {
            "name": "麻薯多多托育中心",
            "amount": 1500.0
          },
          {
            "name": "桐城市洁源塑业有限公司/安吉尔净水器能率燃气热水器",
            "amount": 1500.0
          },
          {
            "name": "新视野教育",
            "amount": 1500.0
          }
        ]
      },
      {
        "name": "赵北平",
        "target": 20000,
        "revenue": 4300.0,
        "opportunity": 27500.0,
        "customers": [
          {
            "name": "安徽福美汽车零部件有限公司",
            "amount": 5600.0
          },
          {
            "name": "佳琪塑业一次性雨衣厂",
            "amount": 2200.0
          },
          {
            "name": "桐城新创焦桐文化传媒有限公司+桐城星汉马文化发展有限公司",
            "amount": 2200.0
          },
          {
            "name": "安徽顺驰电缆股份有限公司",
            "amount": 2200.0
          },
          {
            "name": "桐城市天之蓝制刷厂",
            "amount": 1500.0
          },
          {
            "name": "青枝制衣",
            "amount": 1500.0
          },
          {
            "name": "桐城市海尔光伏运营中心",
            "amount": 1500.0
          },
          {
            "name": "桐城市昌明汽车修理有限公司+昌明汽贸",
            "amount": 1500.0
          }
        ]
      },
      {
        "name": "林琼",
        "target": 20000,
        "revenue": 2400.0,
        "opportunity": 11200.0,
        "customers": [
          {
            "name": "漫酌小酒馆",
            "amount": 2200.0
          },
          {
            "name": "桐城市优点商贸+鸣智塑料厂",
            "amount": 1500.0
          },
          {
            "name": "桐城市天堂韵雨衣厂",
            "amount": 1500.0
          },
          {
            "name": "金格网络科技有限公司",
            "amount": 900.0
          },
          {
            "name": "沪武高速青草服务区餐厅",
            "amount": 900.0
          },
          {
            "name": "桐城市龙眠街道同辉广告设计部",
            "amount": 900.0
          },
          {
            "name": "安徽锦之鑫包装材料有限公司",
            "amount": 900.0
          },
          {
            "name": "安徽友拓环保包装科技有限公司",
            "amount": 900.0
          }
        ]
      },
      {
        "name": "杨学晶",
        "target": 20000,
        "revenue": 9500.0,
        "opportunity": 16700.0,
        "customers": [
          {
            "name": "崇贤人力+桐城市晨鑫人力资源服务部、桐城市信诚家政服务部",
            "amount": 3600.0
          },
          {
            "name": "安徽银灵塑业有限公司",
            "amount": 2200.0
          },
          {
            "name": "安徽日升塑料有限公司",
            "amount": 2200.0
          },
          {
            "name": "海晶塑胶复合袋+桐城市海晶塑胶有限公司",
            "amount": 1500.0
          },
          {
            "name": "安庆敏航汽车部件有限公司",
            "amount": 1500.0
          },
          {
            "name": "念一雨具/桐城市锦邦包装有限公司+知意雨具",
            "amount": 1500.0
          },
          {
            "name": "桐城市金替网络信息技术有限公司+桐城市壮壮电子厂",
            "amount": 1500.0
          },
          {
            "name": "科迪地膜+科迪橡塑",
            "amount": 900.0
          }
        ]
      }
    ],
    "guoyang": [
      {
        "name": "王超",
        "target": 16323,
        "revenue": 0.0,
        "opportunity": 3800.0,
        "customers": [
          {
            "name": "华途人力资源(河北)有限公司",
            "amount": 3800.0
          }
        ]
      },
      {
        "name": "周兴亮",
        "target": 16323,
        "revenue": 0.0,
        "opportunity": 2560.0,
        "customers": [
          {
            "name": "莱安蓬布厂",
            "amount": 1880.0
          },
          {
            "name": "乐泰集团涡阳分公司",
            "amount": 680.0
          }
        ]
      }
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

// 取站点月度目标：中央 targets.json（window.TARGETS）> 本地覆盖 > 文件默认
function getSiteTarget(siteKey) {
  if (window.TARGETS && window.TARGETS.sites && window.TARGETS.sites[siteKey] != null) return window.TARGETS.sites[siteKey];
  const overrides = loadSiteTargets();
  if (overrides[siteKey] != null) return overrides[siteKey];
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
