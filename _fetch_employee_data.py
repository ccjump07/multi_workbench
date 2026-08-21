#!/usr/bin/env python3
"""
员工看板 + 销售排名 数据拉取脚本

功能：
1. 从OpenAPI拉取订单数据（复用board_fetch.py的拉取逻辑）
2. 按员工+年份聚合，生成员工看板数据（employee_data.json）
3. 按日聚合，生成销售排名数据（sales_data.json）
4. 输出到 /Users/cc/Desktop/多站点工作台/data/

用法：
python3 _fetch_employee_data.py [月份] [站点列表]
例：
python3 _fetch_employee_data.py 2026-08 凤阳,忻州,界首,怀远,固镇
python3 _fetch_employee_data.py  # 默认当前月，全部5站
"""

import json
import requests
import os
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import sys

# 北京时区
BJ_TZ = timezone(timedelta(hours=8))

# 凭证路径
CREDENTIALS_DIR = os.path.expanduser("~/.workbuddy/credentials")
OPENAPI_CREDS = os.path.join(CREDENTIALS_DIR, "talents_openapi.json")

# 输出路径
OUTPUT_DIR = "/Users/cc/Desktop/多站点工作台/data"

# 站点配置（从凭证读取，这里定义别名映射）
SITE_ALIASES = {
    "凤阳": "fengyang",
    "忻州": "xinzhou",
    "界首": "jieshou",
    "怀远": "huaiyuan",
    "固镇": "guzhen"
}

def load_openapi_keys():
    """加载OpenAPI凭证"""
    with open(OPENAPI_CREDS, 'r') as f:
        return json.load(f)

def fetch_range(site_cn, start_dt, end_dt):
    """
    拉取指定站点在 [start_dt, end_dt] 时间段内的订单（北京时间入参，自动转UTC）
    返回订单列表，每个订单包含：
    - id: 订单ID
    - amount: 金额
    - created_at: 创建时间（UTC）
    - open_vip_type: 会员类型（1=新签，2=续费）
    - company_id: 企业ID
    - user_id: 销售人员ID
    """
    keys = load_openapi_keys()
    
    if site_cn not in keys:
        print(f"⚠️  站点 {site_cn} 不在凭证中，跳过")
        return []
    
    domain = keys[site_cn]['domain']
    api_key = keys[site_cn]['key']
    
    # 转UTC（老版5站用UTC时间）
    from_str = start_dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    to_str = end_dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    
    url = f"https://{domain}/openapi/order/list"
    headers = {"X-Api-Key": api_key}
    params = {
        "from": from_str,
        "to": to_str,
        "status": 1,  # 已支付
        "limit": 100,
        "offset": 0
    }
    
    all_orders = []
    while True:
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            
            result = data.get('data', {})
            orders = result.get('list', []) if isinstance(result, dict) else []
            total = result.get('total', 0) if isinstance(result, dict) else 0
            
            if not orders:
                break
            
            all_orders.extend(orders)
            
            if len(all_orders) >= total:
                break
            
            params['offset'] += 100
        except Exception as e:
            print(f"⚠️  拉取 {site_cn} 订单失败: {e}")
            break
    
    return all_orders

def fetch_all_years_orders(site_cn):
    """
    按自然年拉取一个站点 2023-2026 年的全部订单（每年一次请求，共4次/站）
    """
    all_orders = []
    for year in [2023, 2024, 2025, 2026]:
        start_dt = datetime(year, 1, 1, 0, 0, 0, tzinfo=BJ_TZ)
        end_dt = datetime(year, 12, 31, 23, 59, 59, tzinfo=BJ_TZ)
        orders = fetch_range(site_cn, start_dt, end_dt)
        print(f"  {site_cn} {year}年: {len(orders)} 条")
        all_orders.extend(orders)
    
    return all_orders

def aggregate_by_employee(orders):
    """
    按员工+年份聚合订单数据
    返回格式：
    {
        "employee_name": {
            "2023": {
                "total_amount": 12345,
                "new_sign": {"amount": 1000, "count": 2},
                "renew": {"amount": 11345, "count": 3},
                "orders": [...]
            },
            "2024": {...},
            "2025": {...},
            "2026": {...}
        }
    }
    """
    # 需要先获取员工姓名映射（这里简化处理，用user_id作为key）
    # 实际应该从admin后台拉取员工信息
    
    employee_data = defaultdict(lambda: defaultdict(lambda: {
        "total_amount": 0,
        "new_sign": {"amount": 0, "count": 0, "orders": []},
        "renew": {"amount": 0, "count": 0, "orders": []}
    }))
    
    for order in orders:
        user_id = order.get('user_id')
        if not user_id:
            continue
        
        # UTC时间转北京时间
        created_at_utc = order.get('created_at', '')
        if not created_at_utc:
            continue
        
        # 解析UTC时间（格式：2026-08-01T12:34:56.000Z）
        try:
            dt_utc = datetime.fromisoformat(created_at_utc.replace('Z', '+00:00'))
            dt_bj = dt_utc.astimezone(BJ_TZ)
            year = dt_bj.year
            month = dt_bj.month
            day = dt_bj.day
        except:
            continue
        
        amount = order.get('amount', 0)
        vip_type = order.get('open_vip_type', 0)
        
        # 聚合
        emp = employee_data[user_id][year]
        emp['total_amount'] += amount
        
        if vip_type == 1:  # 新签
            emp['new_sign']['amount'] += amount
            emp['new_sign']['count'] += 1
            emp['new_sign']['orders'].append({
                'id': order.get('id'),
                'amount': amount,
                'company_id': order.get('company_id'),
                'created_at': created_at_utc,
                'year': year,
                'month': month,
                'day': day
            })
        elif vip_type == 2:  # 续费
            emp['renew']['amount'] += amount
            emp['renew']['count'] += 1
            emp['renew']['orders'].append({
                'id': order.get('id'),
                'amount': amount,
                'company_id': order.get('company_id'),
                'created_at': created_at_utc,
                'year': year,
                'month': month,
                'day': day
            })
    
    return dict(employee_data)

def aggregate_by_day(orders, site_cn):
    """
    按日聚合订单数据（用于销售排名）
    返回格式：
    {
        "1": {
            "amount": 1234,
            "orders": 3,
            "list": [
                {"name": "员工A", "amount": 500, "company": "公司A", "plan": "新签会员", "kind": "新签"},
                ...
            ]
        },
        "2": {...},
        ...
    }
    """
    daily_data = defaultdict(lambda: {
        "amount": 0,
        "orders": 0,
        "list": []
    })
    
    for order in orders:
        created_at_utc = order.get('created_at', '')
        if not created_at_utc:
            continue
        
        try:
            dt_utc = datetime.fromisoformat(created_at_utc.replace('Z', '+00:00'))
            dt_bj = dt_utc.astimezone(BJ_TZ)
            day = dt_bj.day
        except:
            continue
        
        amount = order.get('amount', 0)
        user_id = order.get('user_id')
        company_id = order.get('company_id')
        vip_type = order.get('open_vip_type', 0)
        
        # 这里简化处理，实际应该从admin后台拉取员工姓名和企业名称
        employee_name = f"员工{user_id}" if user_id else "未分配"
        company_name = f"企业{company_id}" if company_id else "未知"
        
        kind = "新签" if vip_type == 1 else ("续费" if vip_type == 2 else "其他")
        plan = f"{kind}会员"
        
        daily_data[str(day)]['amount'] += amount
        daily_data[str(day)]['orders'] += 1
        daily_data[str(day)]['list'].append({
            "name": employee_name,
            "amount": amount,
            "company": company_name,
            "plan": plan,
            "kind": kind
        })
    
    return dict(daily_data)

def fetch_employee_names(sites):
    """
    从admin后台拉取员工姓名映射
    这里简化处理，返回user_id到姓名的映射
    实际应该调用 /talents-admin-api/v2/user/list 接口
    """
    # TODO: 实现真实的员工姓名拉取
    # 目前用user_id作为占位符
    return {}

def main():
    # 解析参数
    if len(sys.argv) > 1:
        month_str = sys.argv[1]  # 格式：2026-08
        year, month = map(int, month_str.split('-'))
    else:
        now = datetime.now()
        year = now.year
        month = now.month
    
    if len(sys.argv) > 2:
        sites_str = sys.argv[2]  # 格式：凤阳,忻州,界首,怀远,固镇
        sites = sites_str.split(',')
    else:
        sites = ["凤阳", "忻州", "界首", "怀远", "固镇"]
    
    print(f"📊 开始拉取数据：{year}-{month:02d}，站点：{', '.join(sites)}")
    print()
    
    # 拉取员工姓名映射（TODO: 实现）
    employee_names = fetch_employee_names(sites)
    
    # 员工看板数据
    employee_board_data = {"sites": {}}
    
    # 销售排名数据
    sales_rank_data = {
        "siteMeta": {
            "fengyang": {"name": "凤阳", "stage": "成熟", "stageClass": "s-mature", "color": "#1a9c5b", "bg": "#e8f4ee", "monthTarget": 100000, "dailyTarget": 3226},
            "xinzhou": {"name": "忻州", "stage": "瓶颈", "stageClass": "s-bottleneck", "color": "#e0483e", "bg": "#fdeaea", "monthTarget": 50000, "dailyTarget": 1613},
            "jieshou": {"name": "界首", "stage": "成长", "stageClass": "s-grow", "color": "#2f6fed", "bg": "#eaf1fd", "monthTarget": 60000, "dailyTarget": 1935},
            "huaiyuan": {"name": "怀远", "stage": "冷启动", "stageClass": "s-cold", "color": "#7c3aed", "bg": "#f0eafd", "monthTarget": 30000, "dailyTarget": 968},
            "guzhen": {"name": "固镇", "stage": "冷启动", "stageClass": "s-cold", "color": "#7c3aed", "bg": "#f0eafd", "monthTarget": 25000, "dailyTarget": 806}
        },
        "salespeople": {
            "fengyang": ["杨维志", "朱愿愿", "吴凤", "孙念婷", "陈方运"],
            "xinzhou": ["王强", "李梅", "张伟", "刘洋"],
            "jieshou": ["陈晨", "周杰", "赵敏", "孙丽"],
            "huaiyuan": ["吴刚", "郑华", "钱波"],
            "guzhen": ["黄磊", "林涛", "何静"]
        },
        "sites": {}
    }
    
    # 逐站拉取
    for site_cn in sites:
        print(f"\n{'='*60}")
        print(f"📍 处理站点：{site_cn}")
        print(f"{'='*60}")
        
        site_key = SITE_ALIASES[site_cn]
        
        # 拉取该站点全部年份的订单
        all_orders = fetch_all_years_orders(site_cn)
        
        if not all_orders:
            print(f"⚠️  {site_cn} 无订单数据，跳过")
            continue
        
        # 按员工聚合
        emp_data = aggregate_by_employee(all_orders)
        
        # 替换user_id为员工姓名
        site_employee_data = {}
        for user_id, years in emp_data.items():
            emp_name = employee_names.get(user_id, f"员工{user_id}")
            site_employee_data[emp_name] = years
        
        employee_board_data["sites"][site_key] = site_employee_data
        
        # 按日聚合（只处理当前月）
        current_month_orders = [o for o in all_orders if o.get('created_at', '').startswith(f"{year}-{month:02d}")]
        daily_data = aggregate_by_day(current_month_orders, site_cn)
        sales_rank_data["sites"][site_key] = daily_data
        
        print(f"✓ {site_cn} 员工聚合完成：{len(site_employee_data)} 人")
        print(f"✓ {site_cn} 日聚合完成：{len(daily_data)} 天")
    
    # 输出文件
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 员工看板数据
    emp_file = os.path.join(OUTPUT_DIR, "employee_data.json")
    with open(emp_file, 'w', encoding='utf-8') as f:
        json.dump(employee_board_data, f, ensure_ascii=False, indent=2)
    print(f"\n✅ 员工看板数据已保存：{emp_file}")
    
    # 销售排名数据
    sales_file = os.path.join(OUTPUT_DIR, "sales_data.json")
    with open(sales_file, 'w', encoding='utf-8') as f:
        json.dump(sales_rank_data, f, ensure_ascii=False, indent=2)
    print(f"✅ 销售排名数据已保存：{sales_file}")
    
    print(f"\n🎉 数据拉取完成！")

if __name__ == "__main__":
    main()
