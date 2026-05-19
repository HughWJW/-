from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.utils import secure_filename
import pandas as pd
import numpy as np
import io
import os
from datetime import datetime, date, timedelta
import calendar
import webbrowser
import threading
import math


# ============================================================
# 智能预测算法模块
# ============================================================

PRODUCT_COLUMNS = ['broadband', 'sim_card', 'family_share', 'home_security',
                   'watch_anytime', 'audio_visual_elf', 'data_worry_free']


def linear_regression_forecast(daily_values, days_remaining):
    """
    线性回归预测：对每日累计值拟合直线，外推至月末。
    daily_values: 每天的总量值列表（按日期升序）
    """
    n = len(daily_values)
    if n < 2:
        return round(daily_values[-1] + (daily_values[-1] / max(n, 1)) * days_remaining) if n > 0 else 0

    x = np.arange(1, n + 1, dtype=float)
    y = np.array(daily_values, dtype=float)

    slope, intercept = np.polyfit(x, y, 1)
    last_day = n + days_remaining
    forecast = slope * last_day + intercept
    return max(0, round(forecast))


def exponential_smoothing_forecast(daily_values, days_remaining, alpha=0.3):
    """
    指数平滑预测：对每日新增量做一次指数平滑，推算月末。
    """
    n = len(daily_values)
    if n < 2:
        return round(daily_values[-1] + (daily_values[-1] / max(n, 1)) * days_remaining) if n > 0 else 0

    daily_increments = [daily_values[0]]
    for i in range(1, n):
        daily_increments.append(daily_values[i] - daily_values[i - 1])

    smoothed = daily_increments[0]
    for i in range(1, n):
        smoothed = alpha * daily_increments[i] + (1 - alpha) * smoothed

    smoothed = max(0, smoothed)
    forecast = daily_values[-1] + smoothed * days_remaining
    return max(0, round(forecast))


def weighted_moving_average_forecast(daily_values, days_remaining, window=5):
    """
    加权移动平均预测：最近 N 天日均产出加权（越近权重越大）。
    """
    n = len(daily_values)
    if n < 2:
        return round(daily_values[-1] + (daily_values[-1] / max(n, 1)) * days_remaining) if n > 0 else 0

    daily_increments = [daily_values[0]]
    for i in range(1, n):
        daily_increments.append(daily_values[i] - daily_values[i - 1])

    window = min(window, n)
    recent = daily_increments[-window:]
    weights = np.arange(1, len(recent) + 1, dtype=float)
    weights = weights / weights.sum()
    weighted_avg = np.dot(recent, weights)
    weighted_avg = max(0, weighted_avg)

    forecast = daily_values[-1] + weighted_avg * days_remaining
    return max(0, round(forecast))


def recent_trend_forecast(daily_values, days_remaining):
    """
    近期趋势预测：取最近3天日均产出（更能反映最新趋势）。
    """
    n = len(daily_values)
    if n < 2:
        return round(daily_values[-1] + (daily_values[-1] / max(n, 1)) * days_remaining) if n > 0 else 0

    daily_increments = [daily_values[0]]
    for i in range(1, n):
        daily_increments.append(daily_values[i] - daily_values[i - 1])

    recent_n = min(3, n)
    recent_avg = sum(daily_increments[-recent_n:]) / recent_n
    recent_avg = max(0, recent_avg)

    forecast = daily_values[-1] + recent_avg * days_remaining
    return max(0, round(forecast))


def simple_average_forecast(daily_values, days_remaining):
    """
    简单日均预测（原始方法）：整个期间日均产出 × 剩余天数。
    """
    n = len(daily_values)
    if n == 0:
        return 0
    daily_avg = daily_values[-1] / n
    forecast = daily_values[-1] + daily_avg * days_remaining
    return max(0, round(forecast))


def ensemble_forecast(daily_values, days_remaining):
    """
    集成预测：加权综合多种模型结果。
    权重：线性回归 0.25, 指数平滑 0.20, 加权移动平均 0.20, 近期趋势 0.25, 简单日均 0.10
    """
    if len(daily_values) < 2:
        return simple_average_forecast(daily_values, days_remaining)

    f1 = linear_regression_forecast(daily_values, days_remaining)
    f2 = exponential_smoothing_forecast(daily_values, days_remaining, alpha=0.3)
    f3 = weighted_moving_average_forecast(daily_values, days_remaining)
    f4 = recent_trend_forecast(daily_values, days_remaining)
    f5 = simple_average_forecast(daily_values, days_remaining)

    predictions = [f1, f2, f3, f4, f5]
    ensemble = 0.25 * f1 + 0.20 * f2 + 0.20 * f3 + 0.25 * f4 + 0.10 * f5

    std_dev = np.std(predictions, ddof=1) if len(predictions) > 1 else 0

    return {
        'ensemble': max(0, round(ensemble)),
        'linear_regression': f1,
        'exponential_smoothing': f2,
        'weighted_moving_average': f3,
        'recent_trend': f4,
        'simple_average': f5,
        'confidence_68_low': max(0, round(ensemble - std_dev)),
        'confidence_68_high': max(0, round(ensemble + std_dev)),
        'confidence_95_low': max(0, round(ensemble - 1.96 * std_dev)),
        'confidence_95_high': max(0, round(ensemble + 1.96 * std_dev)),
        'model_std': round(std_dev, 2)
    }


def detect_trend(daily_values):
    """
    趋势检测：判断业务增长是加速、减速还是平稳。
    返回：'accelerating'（加速增长）, 'decelerating'（减速）, 'stable'（平稳）
    """
    n = len(daily_values)
    if n < 4:
        return 'stable'

    daily_increments = [daily_values[0]]
    for i in range(1, n):
        daily_increments.append(daily_values[i] - daily_values[i - 1])

    half = n // 2
    first_half_avg = sum(daily_increments[1:half + 1]) / max(half, 1)
    second_half_avg = sum(daily_increments[half + 1:]) / max(n - half - 1, 1)

    if second_half_avg > first_half_avg * 1.15:
        return 'accelerating'
    elif second_half_avg < first_half_avg * 0.85:
        return 'decelerating'
    else:
        return 'stable'


def calculate_growth_rate(daily_values):
    """
    计算近期增长率（近7天 vs 前7天对比）。
    """
    n = len(daily_values)
    if n < 4:
        return 0.0

    daily_increments = [daily_values[0]]
    for i in range(1, n):
        daily_increments.append(daily_values[i] - daily_values[i - 1])

    recent_n = min(7, n)
    recent_avg = sum(daily_increments[-recent_n:]) / recent_n

    if n > recent_n:
        earlier_avg = sum(daily_increments[-(recent_n * 2):-recent_n]) / max(recent_n, 1)
    else:
        earlier_avg = recent_avg

    if earlier_avg > 0:
        return round((recent_avg - earlier_avg) / earlier_avg * 100, 2)
    return 0.0


app = Flask(__name__, static_folder='../frontend', static_url_path='')
# ... existing code ...
# 配置跨域
CORS(app)

# 数据库配置 - 使用 SQLite 以便演示
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///business.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- 根路由 (用于验证后端是否启动) ---
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'staff.html')


# --- 数据库模型 ---

class DistrictBusiness(db.Model):
    __tablename__ = 'district_business'
    id = db.Column(db.Integer, primary_key=True)
    district = db.Column(db.String(50), nullable=False)
    target_volume = db.Column(db.Integer, default=0)
    small_gift_bag = db.Column(db.Integer, default=0)
    home_security = db.Column(db.Integer, default=0)
    broadband = db.Column(db.Integer, default=0)
    sim_card = db.Column(db.Integer, default=0)
    family_share = db.Column(db.Integer, default=0)
    watch_anytime = db.Column(db.Integer, default=0)
    audio_visual_elf = db.Column(db.Integer, default=0)
    data_worry_free = db.Column(db.Integer, default=0)
    total_volume = db.Column(db.Integer, default=0)
    month_on_month = db.Column(db.Numeric(10, 2), default=0.00)
    per_capita = db.Column(db.Numeric(10, 2), default=0.00)
    progress_value = db.Column(db.Numeric(10, 4), default=0.0000)
    supervisor = db.Column(db.String(50))

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

class StaffBusiness(db.Model):
    __tablename__ = 'staff_business'
    id = db.Column(db.Integer, primary_key=True)
    district = db.Column(db.String(50), nullable=False)
    grid_center = db.Column(db.String(100))
    staff_name = db.Column(db.String(50), nullable=False)
    assessment_count = db.Column(db.Integer, default=0)
    broadband = db.Column(db.Integer, default=0)
    sim_card = db.Column(db.Integer, default=0)
    family_share = db.Column(db.Integer, default=0)
    home_security = db.Column(db.Integer, default=0)
    watch_anytime = db.Column(db.Integer, default=0)
    audio_visual_elf = db.Column(db.Integer, default=0)
    data_worry_free = db.Column(db.Integer, default=0)
    total_count = db.Column(db.Integer, default=0)
    deduction = db.Column(db.Numeric(10, 2), default=0.00)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

class DailySnapshot(db.Model):
    __tablename__ = 'daily_snapshot'
    id = db.Column(db.Integer, primary_key=True)
    district = db.Column(db.String(50), nullable=False)
    snapshot_date = db.Column(db.Date, nullable=False)
    broadband = db.Column(db.Integer, default=0)
    sim_card = db.Column(db.Integer, default=0)
    family_share = db.Column(db.Integer, default=0)
    home_security = db.Column(db.Integer, default=0)
    watch_anytime = db.Column(db.Integer, default=0)
    audio_visual_elf = db.Column(db.Integer, default=0)
    data_worry_free = db.Column(db.Integer, default=0)
    total_count = db.Column(db.Integer, default=0)
    staff_count = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {c.name: str(getattr(self, c.name)) if isinstance(getattr(self, c.name), (db.Date,)) else getattr(self, c.name) for c in self.__table__.columns}


class SnapshotMeta(db.Model):
    __tablename__ = 'snapshot_meta'
    id = db.Column(db.Integer, primary_key=True)
    last_snapshot_date = db.Column(db.Date, nullable=True)
    snapshot_count = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {'last_snapshot_date': str(self.last_snapshot_date) if self.last_snapshot_date else None, 'snapshot_count': self.snapshot_count}


# --- API 接口 ---

# 1. 区县数据接口
@app.route('/api/districts', methods=['GET'])
def get_districts():
    district = request.args.get('district')
    supervisor = request.args.get('supervisor')
    
    query = DistrictBusiness.query
    if district:
        query = query.filter(DistrictBusiness.district.like(f'%{district}%'))
    if supervisor:
        query = query.filter(DistrictBusiness.supervisor.like(f'%{supervisor}%'))
    
    results = query.all()
    return jsonify([r.to_dict() for r in results])

@app.route('/api/districts', methods=['POST'])
def add_district():
    data = request.json
    new_item = DistrictBusiness(**data)
    db.session.add(new_item)
    db.session.commit()
    return jsonify({'message': 'Success', 'id': new_item.id}), 201

@app.route('/api/districts/<int:id>', methods=['PUT'])
def update_district(id):
    item = DistrictBusiness.query.get_or_404(id)
    data = request.json
    for key, value in data.items():
        if hasattr(item, key):
            setattr(item, key, value)
    db.session.commit()
    return jsonify({'message': 'Updated'})

@app.route('/api/districts/<int:id>', methods=['DELETE'])
def delete_district(id):
    item = DistrictBusiness.query.get_or_404(id)
    db.session.delete(item)
    db.session.commit()
    return jsonify({'message': 'Deleted'})

@app.route('/api/staff/clear', methods=['POST'])
def clear_staff():
    try:
        db.session.query(StaffBusiness).delete()
        db.session.commit()
        return jsonify({'message': '所有业务数据已成功清理'})
    except Exception as e:
        return jsonify({'message': f'清理失败: {str(e)}'}), 500

# 2. 人员数据接口
@app.route('/api/staff', methods=['GET'])
def get_staff():
    district = request.args.get('district')
    name = request.args.get('name')
    
    query = StaffBusiness.query
    if district:
        query = query.filter(StaffBusiness.district.like(f'%{district}%'))
    if name:
        query = query.filter(StaffBusiness.staff_name.like(f'%{name}%'))
    
    results = query.all()
    return jsonify([r.to_dict() for r in results])

# 3. 统计接口
@app.route('/api/stats', methods=['GET'])
def get_stats():
    # 3.1 业务总量 (从人员明细表聚合，因为区县汇总表已被删除/废弃)
    total_data = db.session.query(
        db.func.sum(StaffBusiness.broadband).label('broadband'),
        db.func.sum(StaffBusiness.sim_card).label('sim_card'),
        db.func.sum(StaffBusiness.family_share).label('family_share'),
        db.func.sum(StaffBusiness.home_security).label('home_security'),
        db.func.sum(StaffBusiness.watch_anytime).label('watch_anytime'),
        db.func.sum(StaffBusiness.audio_visual_elf).label('audio_visual_elf'),
        db.func.sum(StaffBusiness.data_worry_free).label('data_worry_free'),
        db.func.sum(StaffBusiness.total_count).label('total')
    ).first()
    
    # 3.2 区县排名 (按总计排序)
    district_ranking = db.session.query(
        StaffBusiness.district,
        db.func.sum(StaffBusiness.total_count).label('total_volume')
    ).group_by(StaffBusiness.district).order_by(db.desc('total_volume')).all()
    
    # 3.3 员工 Top 10
    staff_top10 = StaffBusiness.query.order_by(StaffBusiness.total_count.desc()).limit(10).all()
    
    # 3.4 扣款分析 (按区县聚合扣款金额)
    deduction_data = db.session.query(
        StaffBusiness.district,
        db.func.sum(StaffBusiness.deduction).label('total_deduction')
    ).group_by(StaffBusiness.district).order_by(db.desc('total_deduction')).all()

    return jsonify({
        'total_summary': {
            'broadband': int(total_data.broadband or 0),
            'sim_card': int(total_data.sim_card or 0),
            'family_share': int(total_data.family_share or 0),
            'home_security': int(total_data.home_security or 0),
            'watch_anytime': int(total_data.watch_anytime or 0),
            'audio_visual_elf': int(total_data.audio_visual_elf or 0),
            'data_worry_free': int(total_data.data_worry_free or 0),
            'total': int(total_data.total or 0)
        },
        'district_ranking': [{'district': r[0], 'total': int(r[1])} for r in district_ranking],
        'staff_top10': [s.to_dict() for s in staff_top10],
        'deduction_analysis': [{'district': r[0], 'amount': float(r[1])} for r in deduction_data]
    })

@app.route('/api/leaderboard', methods=['GET'])
def get_leaderboard():
    # 获取各个维度的前 5 名
    broadband_top = StaffBusiness.query.order_by(StaffBusiness.broadband.desc()).limit(5).all()
    sim_top = StaffBusiness.query.order_by(StaffBusiness.sim_card.desc()).limit(5).all()
    family_top = StaffBusiness.query.order_by(StaffBusiness.family_share.desc()).limit(5).all()
    total_top = StaffBusiness.query.order_by(StaffBusiness.total_count.desc()).limit(5).all()
    
    return jsonify({
        'broadband': [s.to_dict() for s in broadband_top],
        'sim': [s.to_dict() for s in sim_top],
        'family': [s.to_dict() for s in family_top],
        'total': [s.to_dict() for s in total_top]
    })

def _auto_snapshot():
    try:
        today = date.today()
        existing = SnapshotMeta.query.first()
        if existing and existing.last_snapshot_date == today:
            return

        districts_data = db.session.query(
            StaffBusiness.district,
            db.func.sum(StaffBusiness.broadband).label('broadband'),
            db.func.sum(StaffBusiness.sim_card).label('sim_card'),
            db.func.sum(StaffBusiness.family_share).label('family_share'),
            db.func.sum(StaffBusiness.home_security).label('home_security'),
            db.func.sum(StaffBusiness.watch_anytime).label('watch_anytime'),
            db.func.sum(StaffBusiness.audio_visual_elf).label('audio_visual_elf'),
            db.func.sum(StaffBusiness.data_worry_free).label('data_worry_free'),
            db.func.sum(StaffBusiness.total_count).label('total_count'),
            db.func.count(StaffBusiness.id).label('staff_count')
        ).group_by(StaffBusiness.district).all()

        for d in districts_data:
            snap = DailySnapshot(
                district=d.district,
                snapshot_date=today,
                broadband=int(d.broadband or 0),
                sim_card=int(d.sim_card or 0),
                family_share=int(d.family_share or 0),
                home_security=int(d.home_security or 0),
                watch_anytime=int(d.watch_anytime or 0),
                audio_visual_elf=int(d.audio_visual_elf or 0),
                data_worry_free=int(d.data_worry_free or 0),
                total_count=int(d.total_count or 0),
                staff_count=int(d.staff_count or 0)
            )
            db.session.add(snap)

        if existing:
            existing.last_snapshot_date = today
            existing.snapshot_count = (existing.snapshot_count or 0) + 1
        else:
            db.session.add(SnapshotMeta(last_snapshot_date=today, snapshot_count=1))

        db.session.commit()
    except Exception:
        pass


@app.route('/api/snapshot', methods=['GET'])
def get_snapshots():
    district = request.args.get('district')
    days = request.args.get('days', 30, type=int)

    query = DailySnapshot.query
    if district:
        query = query.filter(DailySnapshot.district == district)

    cutoff = date.today() - timedelta(days=days)
    query = query.filter(DailySnapshot.snapshot_date >= cutoff)
    query = query.order_by(DailySnapshot.snapshot_date.asc())

    results = query.all()
    return jsonify([r.to_dict() for r in results])


@app.route('/api/snapshot', methods=['POST'])
def take_snapshot():
    today = date.today()
    existing = SnapshotMeta.query.first()
    if existing and existing.last_snapshot_date == today:
        return jsonify({'message': '今日快照已存在', 'date': str(today)}), 200

    districts_data = db.session.query(
        StaffBusiness.district,
        db.func.sum(StaffBusiness.broadband).label('broadband'),
        db.func.sum(StaffBusiness.sim_card).label('sim_card'),
        db.func.sum(StaffBusiness.family_share).label('family_share'),
        db.func.sum(StaffBusiness.home_security).label('home_security'),
        db.func.sum(StaffBusiness.watch_anytime).label('watch_anytime'),
        db.func.sum(StaffBusiness.audio_visual_elf).label('audio_visual_elf'),
        db.func.sum(StaffBusiness.data_worry_free).label('data_worry_free'),
        db.func.sum(StaffBusiness.total_count).label('total_count'),
        db.func.count(StaffBusiness.id).label('staff_count')
    ).group_by(StaffBusiness.district).all()

    snapshot_count = 0
    for d in districts_data:
        snap = DailySnapshot(
            district=d.district,
            snapshot_date=today,
            broadband=int(d.broadband or 0),
            sim_card=int(d.sim_card or 0),
            family_share=int(d.family_share or 0),
            home_security=int(d.home_security or 0),
            watch_anytime=int(d.watch_anytime or 0),
            audio_visual_elf=int(d.audio_visual_elf or 0),
            data_worry_free=int(d.data_worry_free or 0),
            total_count=int(d.total_count or 0),
            staff_count=int(d.staff_count or 0)
        )
        db.session.add(snap)
        snapshot_count += 1

    if existing:
        existing.last_snapshot_date = today
        existing.snapshot_count = (existing.snapshot_count or 0) + 1
    else:
        db.session.add(SnapshotMeta(last_snapshot_date=today, snapshot_count=1))

    db.session.commit()
    return jsonify({'message': '快照完成', 'districts': snapshot_count, 'date': str(today)})


@app.route('/api/snapshot/status', methods=['GET'])
def snapshot_status():
    meta = SnapshotMeta.query.first()
    if meta:
        return jsonify(meta.to_dict())
    return jsonify({'last_snapshot_date': None, 'snapshot_count': 0})


@app.route('/api/forecast', methods=['GET'])
def get_forecast_data():
    now = datetime.now()
    current_day = now.day
    _, total_days = calendar.monthrange(now.year, now.month)
    days_remaining = total_days - current_day

    if current_day == 0:
        current_day = 1

    districts_data = db.session.query(
        StaffBusiness.district,
        db.func.sum(StaffBusiness.broadband).label('broadband'),
        db.func.sum(StaffBusiness.sim_card).label('sim_card'),
        db.func.sum(StaffBusiness.family_share).label('family_share'),
        db.func.sum(StaffBusiness.home_security).label('home_security'),
        db.func.sum(StaffBusiness.watch_anytime).label('watch_anytime'),
        db.func.sum(StaffBusiness.audio_visual_elf).label('audio_visual_elf'),
        db.func.sum(StaffBusiness.data_worry_free).label('data_worry_free'),
        db.func.sum(StaffBusiness.total_count).label('total_count')
    ).group_by(StaffBusiness.district).all()

    all_snapshots = DailySnapshot.query.order_by(DailySnapshot.snapshot_date.asc()).all()
    snapshot_by_district = {}
    for s in all_snapshots:
        sd = s.snapshot_date
        if s.district not in snapshot_by_district:
            snapshot_by_district[s.district] = []
        snapshot_by_district[s.district].append({
            'date': str(sd), 'total': s.total_count,
            'broadband': s.broadband, 'sim_card': s.sim_card,
            'family_share': s.family_share, 'home_security': s.home_security,
            'watch_anytime': s.watch_anytime, 'audio_visual_elf': s.audio_visual_elf,
            'data_worry_free': s.data_worry_free
        })

    forecast_results = []
    for d in districts_data:
        district = d.district
        current_total = int(d.total_count or 0)

        snapshots = snapshot_by_district.get(district, [])
        daily_totals = [sn['total'] for sn in snapshots]

        current_totals = {
            'broadband': int(d.broadband or 0),
            'sim_card': int(d.sim_card or 0),
            'family_share': int(d.family_share or 0),
            'home_security': int(d.home_security or 0),
            'watch_anytime': int(d.watch_anytime or 0),
            'audio_visual_elf': int(d.audio_visual_elf or 0),
            'data_worry_free': int(d.data_worry_free or 0)
        }

        if len(daily_totals) >= 2:
            forecast_result = ensemble_forecast(daily_totals, days_remaining)
            trend = detect_trend(daily_totals)
            growth_rate = calculate_growth_rate(daily_totals)
        else:
            daily_avg = current_total / current_day
            simple_forecast = round(daily_avg * total_days)
            forecast_result = {
                'ensemble': simple_forecast,
                'linear_regression': simple_forecast,
                'exponential_smoothing': simple_forecast,
                'weighted_moving_average': simple_forecast,
                'recent_trend': simple_forecast,
                'simple_average': simple_forecast,
                'confidence_68_low': simple_forecast,
                'confidence_68_high': simple_forecast,
                'confidence_95_low': simple_forecast,
                'confidence_95_high': simple_forecast,
                'model_std': 0
            }
            trend = 'stable'
            growth_rate = 0.0

        product_forecasts = {}
        for col in PRODUCT_COLUMNS:
            product_daily = [sn[col] for sn in snapshots]
            if len(product_daily) >= 2:
                pf = ensemble_forecast(product_daily, days_remaining)
                product_forecasts[col] = pf['ensemble']
            else:
                product_forecasts[col] = round(current_totals[col] / current_day * total_days) if current_day > 0 else 0

        daily_avg = round(current_total / current_day, 2) if current_day > 0 else 0

        forecast_results.append({
            'district': district,
            'current_total': current_total,
            'current_products': current_totals,
            'month_end_forecast': forecast_result['ensemble'],
            'daily_avg': daily_avg,
            'days_remaining': days_remaining,
            'forecast_detail': forecast_result,
            'product_forecasts': product_forecasts,
            'trend': trend,
            'growth_rate': growth_rate,
            'snapshot_dates': [sn['date'] for sn in snapshots],
            'snapshot_totals': daily_totals
        })

    return jsonify(forecast_results)

# 4. 导出接口
@app.route('/api/export/districts', methods=['GET'])
def export_districts():
    items = DistrictBusiness.query.all()
    df = pd.DataFrame([r.to_dict() for r in items])
    # 映射中文字段名
    column_map = {
        'district': '区县', 'target_volume': '目标量', 'small_gift_bag': '小福袋',
        'home_security': '看家宝', 'broadband': '宽带', 'sim_card': '号卡',
        'family_share': '全家享', 'watch_anytime': '随心看', 'audio_visual_elf': '视听精灵', 
        'data_worry_free': '流量无忧', 'total_volume': '合计', 'month_on_month': '环比', 
        'per_capita': '人均', 'progress_value': '进度值', 'supervisor': '包管主管'
    }
    df.rename(columns=column_map, inplace=True)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='区县业务')
    output.seek(0)
    
    return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 
                     as_attachment=True, download_name='district_business.xlsx')

@app.route('/api/export/staff', methods=['GET'])
def export_staff():
    items = StaffBusiness.query.all()
    df = pd.DataFrame([r.to_dict() for r in items])
    column_map = {
        'district': '区县', 'grid_center': '网格支撑中心', 'staff_name': '姓名',
        'assessment_count': '考核笔数', 'broadband': '宽带', 'sim_card': '号卡',
        'family_share': '全家享', 'home_security': '看家宝', 'watch_anytime': '随心看',
        'audio_visual_elf': '视听精灵', 'data_worry_free': '流量无忧', 'total_count': '总计',
        'deduction': '扣款'
    }
    df.rename(columns=column_map, inplace=True)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='装维人员明细')
    output.seek(0)
    
    return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 
                     as_attachment=True, download_name='staff_business.xlsx')

# 5. 导入接口
@app.route('/api/import/districts', methods=['POST'])
def import_districts():
    if 'file' not in request.files:
        return jsonify({'message': '未找到文件'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'message': '未选择文件'}), 400
    
    try:
        df = pd.read_excel(file)
        # 1. 清洗数据：删除全空行，并将所有 NaN 替换为 None 或默认值
        df.dropna(how='all', inplace=True)
        df = df.where(pd.notnull(df), None)
        
        district_map = {
            '区县': 'district', '目标量': 'target_volume', '小福袋': 'small_gift_bag',
            '看家宝': 'home_security', '宽带': 'broadband', '号卡': 'sim_card',
            '全家享': 'family_share', '随心看': 'watch_anytime', '视听精灵': 'audio_visual_elf', 
            '流量无忧': 'data_worry_free', '合计': 'total_volume', '环比': 'month_on_month', 
            '人均': 'per_capita', '进度值': 'progress_value', '包管主管': 'supervisor'
        }
        df.rename(columns=district_map, inplace=True)
        records = df.to_dict('records')
        
        import_count = 0
        for rec in records:
            # 2. 必填项校验：如果区县为空，跳过该行
            if not rec.get('district'):
                continue
                
            filtered_rec = {k: v for k, v in rec.items() if hasattr(DistrictBusiness, k)}
            # 3. 处理数值类型的默认值
            for key, val in filtered_rec.items():
                if val is None:
                    if key in ['target_volume', 'small_gift_bag', 'home_security', 'broadband', 'sim_card', 'family_share', 'watch_anytime', 'audio_visual_elf', 'data_worry_free', 'total_volume']:
                        filtered_rec[key] = 0
                    elif key in ['month_on_month', 'per_capita', 'progress_value']:
                        filtered_rec[key] = 0.0
            
            new_item = DistrictBusiness(**filtered_rec)
            db.session.add(new_item)
            import_count += 1
            
        db.session.commit()
        _auto_snapshot()
        return jsonify({'message': f'成功导入 {import_count} 条区县数据'})
    except Exception as e:
        return jsonify({'message': f'导入失败: {str(e)}'}), 500

@app.route('/api/import/staff', methods=['POST'])
def import_staff():
    if 'file' not in request.files:
        return jsonify({'message': '未找到文件'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'message': '未选择文件'}), 400
    
    try:
        df = pd.read_excel(file)
        # 1. 清洗数据
        df.dropna(how='all', inplace=True)
        df = df.where(pd.notnull(df), None)
        
        staff_map = {
            '区县': 'district', '网格支撑中心': 'grid_center', '姓名': 'staff_name',
            '考核笔数': 'assessment_count', '宽带': 'broadband', '号卡': 'sim_card',
            '全家享': 'family_share', '看家宝': 'home_security', '随心看': 'watch_anytime',
            '视听精灵': 'audio_visual_elf', '流量无忧': 'data_worry_free', '总计': 'total_count',
            '扣款': 'deduction'
        }
        df.rename(columns=staff_map, inplace=True)
        records = df.to_dict('records')
        
        # 覆盖逻辑：在导入新数据前，先清空旧数据
        db.session.query(StaffBusiness).delete()
        
        import_count = 0
        for rec in records:
            # 2. 必填项校验：如果姓名或区县为空，跳过
            if not rec.get('staff_name') or not rec.get('district'):
                continue
                
            filtered_rec = {k: v for k, v in rec.items() if hasattr(StaffBusiness, k)}
            # 3. 数值默认值处理
            for key, val in filtered_rec.items():
                if val is None:
                    if key in ['assessment_count', 'broadband', 'sim_card', 'family_share', 'home_security', 'watch_anytime', 'audio_visual_elf', 'data_worry_free', 'total_count']:
                        filtered_rec[key] = 0
                    elif key == 'deduction':
                        filtered_rec[key] = 0.0
            
            new_item = StaffBusiness(**filtered_rec)
            db.session.add(new_item)
            import_count += 1
            
        db.session.commit()

        _auto_snapshot()

        return jsonify({'message': f'成功导入 {import_count} 条人员数据'})
    except Exception as e:
        return jsonify({'message': f'导入失败: {str(e)}'}), 500


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    if os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        def open_browser():
            webbrowser.open('http://127.0.0.1:5000')

        threading.Timer(1.5, open_browser).start()

    app.run(debug=True, port=5000)
else:
    with app.app_context():
        db.create_all()
