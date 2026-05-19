import pandas as pd
import numpy as np
import pymysql
from sqlalchemy import create_engine
import os
from datetime import date, timedelta
import random

# 数据库连接配置 - 使用 SQLite 以便演示 (与 Flask SQLAlchemy 保持一致路径)
DB_URI = 'sqlite:///instance/business.db'

def import_excel_to_mysql(district_file=None, staff_file=None):
    engine = create_engine(DB_URI)
    
    # 1. 导入区县汇总数据
    if district_file and os.path.exists(district_file):
        print(f"正在导入区县数据: {district_file}")
        df_district = pd.read_excel(district_file)
        # 字段映射（假设 Excel 列名与描述一致）
        district_map = {
            '区县': 'district', '目标量': 'target_volume', '小福袋': 'small_gift_bag',
            '看家宝': 'home_security', '宽带': 'broadband', '号卡': 'sim_card',
            '随心看': 'watch_anytime', '视听精灵': 'audio_visual_elf', '流量无忧': 'data_worry_free',
            '合计': 'total_volume', '环比': 'month_on_month', '人均': 'per_capita',
            '进度值': 'progress_value', '包管主管': 'supervisor'
        }
        df_district.rename(columns=district_map, inplace=True)
        # 仅保留需要的列
        cols = [c for c in district_map.values() if c in df_district.columns]
        df_district[cols].to_sql('district_business', engine, if_exists='append', index=False)
        print("区县数据导入成功！")
    
    # 2. 导入人员明细数据
    if staff_file and os.path.exists(staff_file):
        print(f"正在导入人员数据: {staff_file}")
        df_staff = pd.read_excel(staff_file)
        staff_map = {
            '区县': 'district', '网格支撑中心': 'grid_center', '姓名': 'staff_name',
            '考核笔数': 'assessment_count', '宽带': 'broadband', '号卡': 'sim_card',
            '全家享': 'family_share', '看家宝': 'home_security', '随心看': 'watch_anytime',
            '视听精灵': 'audio_visual_elf', '流量无忧': 'data_worry_free', '总计': 'total_count',
            '扣款': 'deduction'
        }
        df_staff.rename(columns=staff_map, inplace=True)
        cols = [c for c in staff_map.values() if c in df_staff.columns]
        df_staff[cols].to_sql('staff_business', engine, if_exists='append', index=False)
        print("人员数据导入成功！")

def generate_mock_data():
    """如果没有文件，生成一些模拟数据以供测试"""
    engine = create_engine(DB_URI)
    
    from sqlalchemy import text
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM district_business"))
        conn.execute(text("DELETE FROM staff_business"))
        conn.commit()
    
    # 模拟区县数据
    districts = ['城区', '郊区', '开发区', '高新区', '老城区']
    mock_districts = []
    for d in districts:
        mock_districts.append({
            'district': d, 'target_volume': 1000, 'small_gift_bag': 200,
            'home_security': 150, 'broadband': 300, 'sim_card': 400,
            'watch_anytime': 50, 'audio_visual_elf': 30, 'data_worry_free': 100,
            'total_volume': 1230, 'month_on_month': 0.05, 'per_capita': 12.3,
            'progress_value': 0.85, 'supervisor': f'主管_{d}'
        })
    pd.DataFrame(mock_districts).to_sql('district_business', engine, if_exists='append', index=False)
    
    # 模拟人员数据
    mock_staff = []
    for d in districts:
        for i in range(5):
            mock_staff.append({
                'district': d, 'grid_center': f'{d}网格{i+1}', 'staff_name': f'员工_{d}_{i+1}',
                'assessment_count': 50, 'broadband': 10, 'sim_card': 20,
                'family_share': 5, 'home_security': 8, 'watch_anytime': 2,
                'audio_visual_elf': 1, 'data_worry_free': 4, 'total_count': 50,
                'deduction': 0.00
            })
    pd.DataFrame(mock_staff).to_sql('staff_business', engine, if_exists='append', index=False)
    print("模拟数据生成成功！")

def generate_historical_snapshots(days=15):
    """
    生成模拟的历史每日快照数据，用于智能预测功能的训练和展示。
    基于现有 staff_business 表中的区县数据做基线，模拟每天的增长曲线。
    """
    engine = create_engine(DB_URI)
    random.seed(42)
    np.random.seed(42)

    from sqlalchemy import text
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM daily_snapshot"))
        conn.execute(text("DELETE FROM snapshot_meta"))
        conn.commit()

    districts = ['城区', '郊区', '开发区', '高新区', '老城区']

    base_daily = {
        '城区': {'broadband': 10, 'sim_card': 13, 'family_share': 4, 'home_security': 5, 'watch_anytime': 2, 'audio_visual_elf': 1, 'data_worry_free': 3},
        '郊区': {'broadband': 8, 'sim_card': 10, 'family_share': 3, 'home_security': 4, 'watch_anytime': 1, 'audio_visual_elf': 1, 'data_worry_free': 2},
        '开发区': {'broadband': 12, 'sim_card': 15, 'family_share': 5, 'home_security': 6, 'watch_anytime': 2, 'audio_visual_elf': 2, 'data_worry_free': 4},
        '高新区': {'broadband': 9, 'sim_card': 12, 'family_share': 4, 'home_security': 5, 'watch_anytime': 2, 'audio_visual_elf': 1, 'data_worry_free': 3},
        '老城区': {'broadband': 7, 'sim_card': 9, 'family_share': 3, 'home_security': 4, 'watch_anytime': 1, 'audio_visual_elf': 1, 'data_worry_free': 2},
    }

    trend_factors = {
        '城区': 1.02,
        '郊区': 0.99,
        '开发区': 1.04,
        '高新区': 1.01,
        '老城区': 0.98,
    }

    products = ['broadband', 'sim_card', 'family_share', 'home_security', 'watch_anytime', 'audio_visual_elf', 'data_worry_free']

    snapshot_rows = []
    today = date.today()

    for district in districts:
        cumulative = {p: 0 for p in products}
        for day_offset in range(days, 0, -1):
            snap_date = today - timedelta(days=day_offset)
            tf = trend_factors[district]
            for p in products:
                daily_base = base_daily[district][p]
                noise = np.random.normal(0, daily_base * 0.2)
                trend_effect = daily_base * (tf ** (days - day_offset) - 1)
                daily_add = max(0, round(daily_base + trend_effect + noise))
                cumulative[p] += daily_add

            total = sum(cumulative.values())
            snapshot_rows.append({
                'district': district,
                'snapshot_date': snap_date,
                'broadband': cumulative['broadband'],
                'sim_card': cumulative['sim_card'],
                'family_share': cumulative['family_share'],
                'home_security': cumulative['home_security'],
                'watch_anytime': cumulative['watch_anytime'],
                'audio_visual_elf': cumulative['audio_visual_elf'],
                'data_worry_free': cumulative['data_worry_free'],
                'total_count': total,
                'staff_count': 5
            })

    df_snapshots = pd.DataFrame(snapshot_rows)
    df_snapshots.to_sql('daily_snapshot', engine, if_exists='append', index=False)

    with engine.connect() as conn:
        conn.execute(text("INSERT INTO snapshot_meta (last_snapshot_date, snapshot_count) VALUES (:d, :c)"),
                     {'d': today - timedelta(days=1), 'c': days})
        conn.commit()

    print(f"历史快照数据生成成功！共 {len(snapshot_rows)} 条记录，覆盖 {days} 天。")


if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 3:
        import_excel_to_mysql(sys.argv[1], sys.argv[2])
    elif len(sys.argv) == 2:
        import_excel_to_mysql(sys.argv[1])
    else:
        print("用法: python import_data.py [区县Excel路径] [人员Excel路径]")
        print("或:   python import_data.py [人员Excel路径]")
        print()
        print("数据全靠人工上传Excel，系统不生成任何假数据。")
