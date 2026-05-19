-- 创建数据库
CREATE DATABASE IF NOT EXISTS business_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE business_db;

-- 1. 区县业务汇总表
CREATE TABLE IF NOT EXISTS district_business (
    id INT AUTO_INCREMENT PRIMARY KEY,
    district VARCHAR(50) NOT NULL COMMENT '区县',
    target_volume INT DEFAULT 0 COMMENT '目标量',
    small_gift_bag INT DEFAULT 0 COMMENT '小福袋',
    home_security INT DEFAULT 0 COMMENT '看家宝',
    broadband INT DEFAULT 0 COMMENT '宽带',
    sim_card INT DEFAULT 0 COMMENT '号卡',
    watch_anytime INT DEFAULT 0 COMMENT '随心看',
    audio_visual_elf INT DEFAULT 0 COMMENT '视听精灵',
    data_worry_free INT DEFAULT 0 COMMENT '流量无忧',
    total_volume INT DEFAULT 0 COMMENT '合计',
    month_on_month DECIMAL(10, 2) DEFAULT 0.00 COMMENT '环比',
    per_capita DECIMAL(10, 2) DEFAULT 0.00 COMMENT '人均',
    progress_value DECIMAL(10, 4) DEFAULT 0.0000 COMMENT '进度值',
    supervisor VARCHAR(50) COMMENT '包管主管'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. 装维人员明细表
CREATE TABLE IF NOT EXISTS staff_business (
    id INT AUTO_INCREMENT PRIMARY KEY,
    district VARCHAR(50) NOT NULL COMMENT '区县',
    grid_center VARCHAR(100) COMMENT '网格支撑中心',
    staff_name VARCHAR(50) NOT NULL COMMENT '姓名',
    assessment_count INT DEFAULT 0 COMMENT '考核笔数',
    broadband INT DEFAULT 0 COMMENT '宽带',
    sim_card INT DEFAULT 0 COMMENT '号卡',
    family_share INT DEFAULT 0 COMMENT '全家享',
    home_security INT DEFAULT 0 COMMENT '看家宝',
    watch_anytime INT DEFAULT 0 COMMENT '随心看',
    audio_visual_elf INT DEFAULT 0 COMMENT '视听精灵',
    data_worry_free INT DEFAULT 0 COMMENT '流量无忧',
    total_count INT DEFAULT 0 COMMENT '总计',
    deduction DECIMAL(10, 2) DEFAULT 0.00 COMMENT '扣款'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
