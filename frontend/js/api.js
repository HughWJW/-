const BASE_URL = 'http://127.0.0.1:5000/api';

const api = {
    // 获取区县数据
    getDistricts: async (params = {}) => {
        const query = new URLSearchParams(params).toString();
        const res = await fetch(`${BASE_URL}/districts?${query}`);
        return res.json();
    },
    
    // 添加区县数据
    addDistrict: async (data) => {
        const res = await fetch(`${BASE_URL}/districts`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        return res.json();
    },
    
    // 更新区县数据
    updateDistrict: async (id, data) => {
        const res = await fetch(`${BASE_URL}/districts/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        return res.json();
    },
    
    // 删除区县数据
    deleteDistrict: async (id) => {
        const res = await fetch(`${BASE_URL}/districts/${id}`, {
            method: 'DELETE'
        });
        return res.json();
    },
    
    // 获取人员数据
    getStaff: async (params = {}) => {
        const query = new URLSearchParams(params).toString();
        const res = await fetch(`${BASE_URL}/staff?${query}`);
        return res.json();
    },
    
    // 获取统计数据
    getStats: async () => {
        const res = await fetch(`${BASE_URL}/stats`);
        return res.json();
    },
    
    // 获取龙虎榜数据
    getLeaderboard: async () => {
        const res = await fetch(`${BASE_URL}/leaderboard`);
        return res.json();
    },
    
    // 获取预测数据
    getForecast: async () => {
        const res = await fetch(`${BASE_URL}/forecast`);
        return res.json();
    },
    
    // 导出区县数据
    exportDistricts: () => {
        window.location.href = `${BASE_URL}/export/districts`;
    },
    
    // 导出人员数据
    exportStaff: () => {
        window.location.href = `${BASE_URL}/export/staff`;
    },
    
    // 导入区县数据
    importDistricts: async (file) => {
        const formData = new FormData();
        formData.append('file', file);
        const res = await fetch(`${BASE_URL}/import/districts`, {
            method: 'POST',
            body: formData
        });
        return res.json();
    },
    
    // 导入人员数据
    importStaff: async (file) => {
        const formData = new FormData();
        formData.append('file', file);
        const res = await fetch(`${BASE_URL}/import/staff`, {
            method: 'POST',
            body: formData
        });
        return res.json();
    },
    
    // 清理所有人员数据
    clearStaff: async () => {
        const res = await fetch(`${BASE_URL}/staff/clear`, {
            method: 'POST'
        });
        return res.json();
    },

    // 获取快照数据
    getSnapshots: async (params = {}) => {
        const query = new URLSearchParams(params).toString();
        const res = await fetch(`${BASE_URL}/snapshot?${query}`);
        return res.json();
    },

    // 执行每日快照
    takeSnapshot: async () => {
        const res = await fetch(`${BASE_URL}/snapshot`, {
            method: 'POST'
        });
        return res.json();
    },

    // 获取快照状态
    getSnapshotStatus: async () => {
        const res = await fetch(`${BASE_URL}/snapshot/status`);
        return res.json();
    }
};
