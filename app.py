#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
短信云端同步服务器
接收Android应用上传的短信并提供网页查看界面
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from datetime import datetime
import json
import os
import threading

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 存储短信的文件路径
SMS_DATA_FILE = 'sms_data.json'
_file_lock = threading.Lock()

def load_sms_data():
    """加载短信数据"""
    if os.path.exists(SMS_DATA_FILE):
        with open(SMS_DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_sms_data(data):
    """保存短信数据（原子写入，先写临时文件再替换）"""
    tmp_file = SMS_DATA_FILE + '.tmp'
    with open(tmp_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_file, SMS_DATA_FILE)

@app.route('/')
def index():
    """网页查看界面"""
    sms_list = load_sms_data()

    # 按时间倒序排列
    sms_list.sort(key=lambda x: x.get('timestamp', 0), reverse=True)

    html_template = '''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>短信同步查看</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
            }
            .header {
                background: white;
                padding: 30px;
                border-radius: 15px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                margin-bottom: 30px;
                text-align: center;
            }
            .header h1 {
                color: #333;
                font-size: 28px;
                margin-bottom: 10px;
            }
            .header p {
                color: #666;
                font-size: 14px;
            }
            .stats {
                display: flex;
                justify-content: space-around;
                margin-top: 20px;
            }
            .stat-item {
                text-align: center;
            }
            .stat-number {
                font-size: 32px;
                font-weight: bold;
                color: #667eea;
            }
            .stat-label {
                font-size: 12px;
                color: #999;
                margin-top: 5px;
            }
            .sms-list {
                display: flex;
                flex-direction: column;
                gap: 15px;
            }
            .sms-card {
                background: white;
                padding: 20px;
                border-radius: 12px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.1);
                transition: transform 0.2s, box-shadow 0.2s;
            }
            .sms-card:hover {
                transform: translateY(-3px);
                box-shadow: 0 8px 25px rgba(0,0,0,0.15);
            }
            .sms-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 12px;
                padding-bottom: 12px;
                border-bottom: 2px solid #f0f0f0;
            }
            .sender {
                font-weight: bold;
                color: #667eea;
                font-size: 16px;
            }
            .time {
                color: #999;
                font-size: 13px;
            }
            .content {
                color: #333;
                line-height: 1.6;
                font-size: 15px;
                word-wrap: break-word;
            }
            .empty-state {
                background: white;
                padding: 60px 30px;
                border-radius: 15px;
                text-align: center;
                box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            }
            .empty-state svg {
                width: 100px;
                height: 100px;
                margin-bottom: 20px;
                opacity: 0.3;
            }
            .empty-state h2 {
                color: #666;
                margin-bottom: 10px;
            }
            .empty-state p {
                color: #999;
                font-size: 14px;
            }
            .refresh-btn {
                position: fixed;
                bottom: 30px;
                right: 30px;
                background: #667eea;
                color: white;
                border: none;
                padding: 15px 25px;
                border-radius: 50px;
                font-size: 14px;
                cursor: pointer;
                box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
                transition: all 0.3s;
            }
            .refresh-btn:hover {
                background: #5568d3;
                transform: scale(1.05);
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>📱 短信同步查看</h1>
                <p>实时查看手机短信内容</p>
                <div class="stats">
                    <div class="stat-item">
                        <div class="stat-number">{{ sms_count }}</div>
                        <div class="stat-label">总短信数</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-number">{{ unique_senders }}</div>
                        <div class="stat-label">发件人数</div>
                    </div>
                </div>
            </div>

            {% if sms_list %}
            <div class="sms-list">
                {% for sms in sms_list %}
                <div class="sms-card">
                    <div class="sms-header">
                        <div class="sender">{{ sms.sender }}</div>
                        <div class="time">{{ sms.time }}</div>
                    </div>
                    <div class="content">{{ sms.content }}</div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <div class="empty-state">
                <svg viewBox="0 0 24 24" fill="currentColor">
                    <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H6l-2 2V4h16v12z"/>
                </svg>
                <h2>暂无短信</h2>
                <p>等待Android应用上传短信数据...</p>
            </div>
            {% endif %}
        </div>

        <button class="refresh-btn" onclick="location.reload()">🔄 刷新</button>

        <script>
            // 每30秒自动刷新一次
            setTimeout(function() {
                location.reload();
            }, 30000);
        </script>
    </body>
    </html>
    '''

    # 计算统计数据
    sms_count = len(sms_list)
    unique_senders = len(set(sms.get('sender', '') for sms in sms_list))

    # 格式化时间
    for sms in sms_list:
        timestamp = sms.get('timestamp', 0)
        sms['time'] = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')

    return render_template_string(html_template,
                                 sms_list=sms_list,
                                 sms_count=sms_count,
                                 unique_senders=unique_senders)

@app.route('/api/sms', methods=['POST'])
def receive_sms():
    """接收Android应用上传的短信"""
    try:
        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'message': '无效的数据'}), 400

        # 验证必需字段
        required_fields = ['sender', 'content', 'timestamp']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'message': f'缺少字段: {field}'}), 400

        # 加载现有数据并保存（加锁防止并发写入损坏文件）
        with _file_lock:
            sms_list = load_sms_data()
            sms_list.append({
                'sender': data['sender'],
                'content': data['content'],
                'timestamp': data['timestamp']
            })
            save_sms_data(sms_list)

        print(f"[新短信] 发件人: {data['sender']}, 内容: {data['content'][:30]}...")

        return jsonify({'success': True, 'message': '短信已保存'}), 200

    except Exception as e:
        print(f"[错误] {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/sms', methods=['GET'])
def get_sms_list():
    """获取短信列表（API接口）"""
    try:
        sms_list = load_sms_data()
        return jsonify({'success': True, 'data': sms_list}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

if __name__ == '__main__':
    print("=" * 50)
    print("短信云端同步服务器")
    print("=" * 50)
    print(f"服务器启动中...")
    print(f"访问地址: http://0.0.0.0:5000")
    print(f"API接口: http://0.0.0.0:5000/api/sms")
    print("=" * 50)

    app.run(host='0.0.0.0', port=5000, debug=True)
