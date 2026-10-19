import api from './client';

export const authApi = {
  login: async (username_or_email, password) => {
    const res = await api.post('/auth/login', { username_or_email, password });
    return res.data;
  },
  getMe: async () => {
    const res = await api.get('/auth/me');
    return res.data;
  },
  logout: async () => {
    const res = await api.post('/auth/logout');
    return res.data;
  },
  updateProfile: async (data) => {
    const res = await api.patch('/auth/me', data);
    return res.data;
  },
  changePassword: async (data) => {
    const res = await api.post('/auth/me/password', data);
    return res.data;
  },
  createUser: async (data) => {
    const res = await api.post('/auth/users', data);
    return res.data;
  }
};

export const statsApi = {
  getSummary: async () => {
    const res = await api.get('/stats/summary');
    return res.data;
  },
  getHealth: async () => {
    const res = await api.get('/health');
    return res.data;
  }
};

export const detectionApi = {
  getLogs: async (params = {}) => {
    const res = await api.get('/detection/logs', { params });
    return res.data;
  },
  analyzeEvent: async (trafficData, autoPrevent = false) => {
    const res = await api.post('/detection/analyze', {
      traffic_data: trafficData,
      auto_prevent: autoPrevent
    });
    return res.data;
  },
  batchAnalyze: async (events, autoPrevent = false) => {
    const res = await api.post('/detection/batch', {
      events,
      auto_prevent: autoPrevent
    });
    return res.data;
  }
};

export const alertsApi = {
  getAlerts: async (params = {}) => {
    const res = await api.get('/alerts', { params });
    return res.data;
  },
  getAlert: async (alertId) => {
    const res = await api.get(`/alerts/${alertId}`);
    return res.data;
  },
  updateAlert: async (alertId, data) => {
    const res = await api.patch(`/alerts/${alertId}`, data);
    return res.data;
  }
};

export const preventionApi = {
  getBlockedIPs: async (params = {}) => {
    const res = await api.get('/prevention/blocked-ips', { params });
    return res.data;
  },
  blockIP: async (payload) => {
    const res = await api.post('/prevention/block', payload);
    return res.data;
  },
  unblockIP: async (payload) => {
    const res = await api.post('/prevention/unblock', payload);
    return res.data;
  },
  getCommands: async (params = {}) => {
    const res = await api.get('/prevention/commands', { params });
    return res.data;
  },
  inspectRule: async (ipAddress) => {
    const res = await api.get(`/prevention/rules/${ipAddress}`);
    return res.data;
  }
};

export const agentsApi = {
  getAgents: async (params = {}) => {
    const res = await api.get('/agents', { params });
    return res.data;
  },
  getAgent: async (agentId) => {
    const res = await api.get(`/agents/${agentId}`);
    return res.data;
  },
  registerAgent: async (payload) => {
    const res = await api.post('/agents/register', payload);
    return res.data;
  },
  deactivateAgent: async (agentId) => {
    const res = await api.delete(`/agents/${agentId}`);
    return res.data;
  },
  pingAgent: async (agentId) => {
    const res = await api.post(`/agents/${agentId}/ping`);
    return res.data;
  },
  pingAllAgents: async () => {
    const res = await api.post('/agents/ping-all');
    return res.data;
  }
};


