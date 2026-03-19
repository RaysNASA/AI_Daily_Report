import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, scrolledtext
import sqlite3
import os
import json
import threading
import requests
from datetime import datetime
import logging
import sys

logging.basicConfig(level=logging.INFO, handlers=[
    logging.FileHandler('app.log', encoding='utf-8')
])
logger = logging.getLogger(__name__)

# ==================== 数据库模块 ====================
class Database:
    def __init__(self):
        import sys
        app_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        app_db_path = os.path.join(app_dir, 'data', 'data.db')
        
        if os.path.exists(app_db_path):
            self.db_path = app_db_path
        else:
            appdata_dir = os.path.join(os.environ.get('APPDATA', '.'), 'AIWorkDaily')
            os.makedirs(appdata_dir, exist_ok=True)
            self.db_path = os.path.join(appdata_dir, 'data.db')
        
        self.init_db()
    
    def init_db(self):
        db_dir = os.path.dirname(self.db_path)
        os.makedirs(db_dir, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                position TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_date TEXT NOT NULL,
                reporter_name TEXT,
                reporter_position TEXT,
                content TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                is_backed_up INTEGER DEFAULT 0
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS app_version (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version_code TEXT NOT NULL,
                version_date TEXT NOT NULL,
                version_num INTEGER NOT NULL,
                update_time TEXT NOT NULL,
                update_summary TEXT,
                UNIQUE(version_code)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    # 通讯录操作
    def add_contact(self, name: str, position: str = '') -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('INSERT INTO contacts (name, position, created_at, updated_at) VALUES (?, ?, ?, ?)', 
                     (name, position, now, now))
        conn.commit()
        contact_id = cursor.lastrowid
        conn.close()
        return contact_id
    
    def update_contact(self, contact_id: int, name: str, position: str):
        conn = self.get_connection()
        cursor = conn.cursor()
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('UPDATE contacts SET name = ?, position = ?, updated_at = ? WHERE id = ?', 
                     (name, position, now, contact_id))
        conn.commit()
        conn.close()
    
    def delete_contact(self, contact_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM contacts WHERE id = ?', (contact_id,))
        conn.commit()
        conn.close()
    
    def get_contacts(self, search: str = '') -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if search:
            cursor.execute('''
                SELECT id, name, position, 
                       datetime(created_at, 'localtime') as created_at, 
                       datetime(updated_at, 'localtime') as updated_at 
                FROM contacts 
                WHERE name LIKE ? OR position LIKE ?
                ORDER BY name
            ''', (f'%{search}%', f'%{search}%'))
        else:
            cursor.execute('SELECT id, name, position, datetime(created_at, \'localtime\') as created_at, datetime(updated_at, \'localtime\') as updated_at FROM contacts ORDER BY name')
        
        results = cursor.fetchall()
        conn.close()
        return results
    
    # 日报操作
    def add_report(self, report_date: str, reporter_name: str = '', 
                   reporter_position: str = '', content: str = '') -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO daily_reports (report_date, reporter_name, reporter_position, content) 
            VALUES (?, ?, ?, ?)
        ''', (report_date, reporter_name, reporter_position, content))
        conn.commit()
        report_id = cursor.lastrowid
        conn.close()
        return report_id
    
    def update_report(self, report_id: int, report_date: str = None,
                      reporter_name: str = None, reporter_position: str = None,
                      content: str = None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        updates = []
        params = []
        
        if report_date is not None:
            updates.append('report_date = ?')
            params.append(report_date)
        if reporter_name is not None:
            updates.append('reporter_name = ?')
            params.append(reporter_name)
        if reporter_position is not None:
            updates.append('reporter_position = ?')
            params.append(reporter_position)
        if content is not None:
            updates.append('content = ?')
            params.append(content)
        
        if updates:
            updates.append('updated_at = CURRENT_TIMESTAMP')
            params.append(report_id)
            
            cursor.execute(f'UPDATE daily_reports SET {", ".join(updates)} WHERE id = ?', params)
            conn.commit()
        
        conn.close()
    
    def delete_report(self, report_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM daily_reports WHERE id = ?', (report_id,))
        conn.commit()
        conn.close()
    
    def get_reports(self, search: str = '') -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if search:
            cursor.execute('''
                SELECT id, report_date, reporter_name, reporter_position, content, created_at, updated_at
                FROM daily_reports 
                WHERE report_date LIKE ? OR reporter_name LIKE ? OR content LIKE ?
                ORDER BY report_date DESC
            ''', (f'%{search}%', f'%{search}%', f'%{search}%'))
        else:
            cursor.execute('SELECT id, report_date, reporter_name, reporter_position, content, created_at, updated_at FROM daily_reports ORDER BY report_date DESC')
        
        results = cursor.fetchall()
        conn.close()
        return results
    
    def get_report_by_date(self, report_date: str) -> tuple:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, report_date, reporter_name, reporter_position, content FROM daily_reports WHERE report_date = ?', (report_date,))
        result = cursor.fetchone()
        conn.close()
        return result
    
    def get_version_from_db(self) -> tuple:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT version_code, version_date, version_num, update_time, update_summary FROM app_version ORDER BY id DESC LIMIT 1')
        result = cursor.fetchone()
        conn.close()
        return result
    
    def get_all_versions_from_db(self) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, version_code, version_date, version_num, update_time, update_summary FROM app_version ORDER BY id DESC')
        results = cursor.fetchall()
        conn.close()
        return results
    
    def save_version_to_db(self, version_code: str, version_date: str, version_num: int, update_summary: str = ''):
        conn = self.get_connection()
        cursor = conn.cursor()
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO app_version (version_code, version_date, version_num, update_time, update_summary) 
                VALUES (?, ?, ?, ?, ?)
            ''', (version_code, version_date, version_num, now, update_summary))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()


# ==================== AI服务模块 ====================
class AIService:
    def __init__(self):
        self.api_url = "https://ark.cn-beijing.volces.com/api/v3/responses"
        self.api_key = ""
        self.model = "doubao-seed-2-0-lite-260215"
        self.timeout = 30
        
        self.max_content_length = 5000
        self.max_requests_per_minute = 3
        self.max_daily_requests = 50
        
        self.request_timestamps = []
        self.daily_request_count = 0
        self.last_reset_date = None
        
        self.usage_warning_threshold = 0.8
    
    def reset_daily_count_if_needed(self):
        today = datetime.now().strftime('%Y-%m-%d')
        if self.last_reset_date != today:
            self.daily_request_count = 0
            self.last_reset_date = today
    
    def can_make_request(self) -> tuple:
        self.reset_daily_count_if_needed()
        
        now = datetime.now().timestamp()
        one_minute_ago = now - 60
        
        self.request_timestamps = [ts for ts in self.request_timestamps if ts > one_minute_ago]
        
        if len(self.request_timestamps) >= self.max_requests_per_minute:
            return False, f"请求过于频繁，请等待{60 - int(now - self.request_timestamps[0])}秒后再试"
        
        if self.daily_request_count >= self.max_daily_requests:
            return False, f"今日请求次数已达上限（{self.max_daily_requests}次），请明天再试"
        
        remaining_daily = self.max_daily_requests - self.daily_request_count
        
        if remaining_daily <= int(self.max_daily_requests * (1 - self.usage_warning_threshold)):
            logger.warning(f"AI用量告警: 今日剩余请求次数仅 {remaining_daily} 次")
        
        return True, ""
    
    def get_usage_info(self) -> dict:
        self.reset_daily_count_if_needed()
        
        now = datetime.now().timestamp()
        self.request_timestamps = [ts for ts in self.request_timestamps if ts > now - 60]
        
        return {
            'requests_this_minute': len(self.request_timestamps),
            'requests_today': self.daily_request_count,
            'max_per_minute': self.max_requests_per_minute,
            'max_per_day': self.max_daily_requests,
            'remaining_daily': self.max_daily_requests - self.daily_request_count
        }
    
    def set_api_key(self, api_key: str):
        self.api_key = api_key
    
    def is_configured(self) -> bool:
        return bool(self.api_key)
    
    def validate_api_key(self) -> tuple:
        if not self.api_key:
            return False, "API密钥未设置", "请先输入API密钥", "在API密钥输入框中输入您的火山引擎API密钥"
        
        if len(self.api_key) < 10:
            return False, "API密钥格式错误", "密钥长度过短", "请检查API密钥是否完整复制，正确密钥通常以sk-开头"
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": self.model,
            "input": "Hello"
        }
        
        try:
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                return True, "验证成功", "API密钥有效", ""
            elif response.status_code == 401:
                return False, "认证失败", "API密钥无效", "请检查：\n1. API密钥是否正确复制\n2. 密钥是否已过期\n3. 是否在火山引擎正确创建了API密钥"
            elif response.status_code == 403:
                return False, "权限不足", "API密钥权限不够", "请检查：\n1. 是否已开通豆包模型服务\n2. API密钥是否有调用权限\n3. 账户是否欠费或已过期"
            elif response.status_code == 404:
                return False, "接口不存在", "API地址或模型不存在", "请检查：\n1. API地址是否正确\n2. 模型名称是否正确\n3. 是否已开通该模型服务"
            elif response.status_code == 422:
                try:
                    error_detail = response.json()
                    detail_msg = error_detail.get('error', {}).get('message', '参数错误')
                    return False, "请求参数错误", detail_msg, "请检查请求格式是否正确"
                except:
                    return False, "请求参数错误", "请求参数格式不正确", "请检查API请求格式是否符合要求"
            elif response.status_code == 429:
                return False, "请求过于频繁", "API请求频率超限", "请稍后再试，或检查API调用频率限制"
            elif response.status_code == 500:
                return False, "服务器内部错误", "API服务暂时不可用", "请稍后再试，如持续出现问题请联系火山引擎技术支持"
            elif response.status_code == 502:
                return False, "网关错误", "服务器网关返回错误", "请稍后再试，可能是服务器负载过高"
            elif response.status_code == 503:
                return False, "服务不可用", "API服务暂时不可用", "请稍后再试，可能是服务维护中"
            else:
                return False, f"未知错误({response.status_code})", f"服务器返回状态码: {response.status_code}", "请检查网络连接后重试"
                
        except requests.exceptions.Timeout:
            return False, "连接超时", "API请求超时", "请检查网络连接，或稍后再试"
        except requests.exceptions.ConnectionError:
            return False, "网络连接失败", "无法连接到API服务器", "请检查：\n1. 网络是否正常\n2. 是否需要代理\n3. 防火墙是否阻止连接"
        except requests.exceptions.SSLError:
            return False, "SSL证书错误", "SSL证书验证失败", "可能是网络环境问题，请检查代理设置或尝试更换网络"
        except Exception as e:
            error_msg = str(e)
            if 'certificate' in error_msg.lower():
                return False, "证书错误", "SSL证书验证失败", "请检查网络环境配置"
            return False, "未知错误", error_msg, "请检查网络连接后重试"
    
    def diagnose_connection_issues(self) -> dict:
        diagnosis = {
            'network_ok': False,
            'api_reachable': False,
            'auth_works': False,
            'model_available': False,
            'issues': [],
            'solutions': []
        }
        
        try:
            test_response = requests.get("https://www.baidu.com", timeout=5)
            diagnosis['network_ok'] = True
        except Exception as e:
            diagnosis['issues'].append(f"无法访问互联网: {str(e)}")
            diagnosis['solutions'].append("请检查网络连接")
        
        if diagnosis['network_ok']:
            try:
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}"
                }
                test_url = "https://ark.cn-beijing.volces.com/api/v3/responses"
                response = requests.post(test_url, headers=headers, json={"model": self.model, "input": "test"}, timeout=10)
                diagnosis['api_reachable'] = True
                
                if response.status_code in [200, 401, 403]:
                    diagnosis['auth_works'] = True
                elif response.status_code == 404:
                    diagnosis['issues'].append("API地址不可用或模型不存在")
                    diagnosis['solutions'].append("请确认模型名称是否正确: doubao-seed-2-0-lite-260215")
                else:
                    diagnosis['issues'].append(f"API返回状态码: {response.status_code}")
                    diagnosis['solutions'].append("请检查API配置是否正确")
            except requests.exceptions.Timeout:
                diagnosis['issues'].append("API服务器连接超时")
                diagnosis['solutions'].append("请稍后再试，或检查网络代理设置")
            except requests.exceptions.ConnectionError as e:
                diagnosis['issues'].append(f"无法连接到API服务器: {str(e)}")
                diagnosis['solutions'].append("请检查：\n1. 网络是否正常\n2. 是否需要代理\n3. API地址是否正确")
            except Exception as e:
                diagnosis['issues'].append(f"连接诊断失败: {str(e)}")
                diagnosis['solutions'].append("请检查网络配置后重试")
        
        return diagnosis
    
    def optimize_text(self, content: str):
        if not self.api_key:
            return False, "", "[ERR_AUTH_001] API密钥未配置\n\n位置: AIService.optimize_text()\n原因: 用户未在设置页面配置API密钥\n\n解决方案: 请在设置页面配置有效的API密钥后重试"
        
        if not content or content.strip() == "":
            return False, "", "[ERR_INPUT_001] 输入内容为空\n\n位置: AIService.optimize_text()\n原因: 编辑器内容为空\n\n解决方案: 请在编辑器中输入需要优化的日报内容后重试"
        
        can_request, error_msg = self.can_make_request()
        if not can_request:
            return False, "", f"[ERR_RATE_001] 请求频率受限\n\n位置: AIService.can_make_request()\n原因: {error_msg}\n\n解决方案: 请等待后重试，或前往设置调整请求限制"
        
        if len(content) > self.max_content_length:
            return False, "", f"[ERR_INPUT_002] 输入内容过长\n\n位置: AIService.optimize_text()\n原因: 输入内容超过{self.max_content_length}字符限制（当前: {len(content)}字符）\n\n解决方案: 请精简内容后重试，建议控制在{self.max_content_length}字符以内"
        
        system_prompt = """你是一个工作日报优化助手。请对用户的工作日报内容进行优化：
1. 优化语言表达，使内容更加清晰、专业
2. 梳理逻辑结构，使汇报更有条理
3. 适当补充完善，使内容更加丰富
4. 保持原文的核心意思不变

请直接输出优化后的内容，不要添加任何解释或前缀。"""
        
        truncated_content = content[:self.max_content_length]
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        user_message = f"请优化以下工作日报内容：\n\n{truncated_content}"
        
        payload = {
            "model": self.model,
            "input": [
                {"type": "message", "role": "system", "content": system_prompt},
                {"type": "message", "role": "user", "content": user_message}
            ]
        }
        
        try:
            self.request_timestamps.append(datetime.now().timestamp())
            self.daily_request_count += 1
            
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=self.timeout)
            response_text = response.text
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    
                    logger.info(f"API响应keys: {list(result.keys())}")
                    logger.info(f"output类型: {type(result.get('output'))}")
                    logger.info(f"output内容: {result.get('output')}")
                    
                    if 'output' in result:
                        output = result['output']
                        
                        if isinstance(output, dict):
                            if 'choices' in output and len(output['choices']) > 0:
                                choice = output['choices'][0]
                                if 'message' in choice and 'content' in choice['message']:
                                    optimized_text = choice['message']['content']
                                    logger.info(f"AI优化成功，本次请求消耗1次，今日已使用{self.daily_request_count}次")
                                    return True, optimized_text, ""
                                elif 'finish_reason' in choice:
                                    if choice['finish_reason'] == 'length':
                                        return False, "", "[ERR_OUTPUT_001] 输出内容过长\n\n位置: API响应处理\n原因: 生成内容超出模型输出token限制\n\n解决方案: 请减少输入内容长度后重试"
                            
                            elif 'message' in output and 'content' in output['message']:
                                optimized_text = output['message']['content']
                                logger.info(f"AI优化成功，本次请求消耗1次，今日已使用{self.daily_request_count}次")
                                return True, optimized_text, ""
                            
                            elif 'text' in output:
                                optimized_text = output['text']
                                logger.info(f"AI优化成功，本次请求消耗1次，今日已使用{self.daily_request_count}次")
                                return True, optimized_text, ""
                        
                        elif isinstance(output, str):
                            optimized_text = output
                            logger.info(f"AI优化成功，本次请求消耗1次，今日已使用{self.daily_request_count}次")
                            return True, optimized_text, ""
                        
                        elif isinstance(output, list) and len(output) > 0:
                            first_item = output[0]
                            logger.info(f"output[0]类型: {type(first_item)}, 内容: {first_item}")
                            
                            if isinstance(first_item, dict):
                                if 'message' in first_item and 'content' in first_item['message']:
                                    optimized_text = first_item['message']['content']
                                    logger.info(f"AI优化成功(output list format)，本次请求消耗1次，今日已使用{self.daily_request_count}次")
                                    return True, optimized_text, ""
                                elif 'text' in first_item:
                                    optimized_text = first_item['text']
                                    logger.info(f"AI优化成功(output text format)，本次请求消耗1次，今日已使用{self.daily_request_count}次")
                                    return True, optimized_text, ""
                    
                    result_keys = list(result.keys()) if isinstance(result, dict) else "非字典类型"
                    output_type = type(result.get('output'))
                    output_repr = str(result.get('output'))[:500]
                    return False, "", f"[ERR_API_001] API响应格式错误\n\n位置: AIService.optimize_text() -> response.json()\n原因: API返回的JSON格式不符合预期\n\n返回的JSON结构:\nKeys: {result_keys}\nOutput类型: {output_type}\nOutput内容: {output_repr}\n\n请检查：\n1. API密钥是否正确\n2. 模型是否已开通服务\n3. 请求参数是否符合要求\n\n如持续出错请运行网络诊断或查看帮助文档"
                except json.JSONDecodeError as e:
                    return False, "", f"[ERR_API_001] API响应格式错误\n\n位置: AIService.optimize_text() -> response.json()\n原因: API返回的不是有效的JSON格式\n\nJSON解析错误: {str(e)}\n\n原始响应内容（前500字符）:\n{response_text[:500]}\n\n解决方案: \n1. 检查API密钥是否正确\n2. 检查网络连接是否稳定\n3. 稍后重试"
            elif response.status_code == 401:
                try:
                    error_detail = response.json()
                    detail_msg = error_detail.get('error', {}).get('message', '未知错误')
                except:
                    detail_msg = response_text[:200]
                return False, "", f"[ERR_AUTH_002] API密钥认证失败\n\n位置: HTTP 401 Unauthorized\n原因: {detail_msg}\n\n解决方案: 请在设置页面重新配置有效的API密钥"
            elif response.status_code == 403:
                try:
                    error_detail = response.json()
                    detail_msg = error_detail.get('error', {}).get('message', '未知错误')
                except:
                    detail_msg = response_text[:200]
                return False, "", f"[ERR_AUTH_003] API密钥权限不足\n\n位置: HTTP 403 Forbidden\n原因: {detail_msg}\n可能原因：\n  1. 未开通豆包模型服务\n  2. 账户余额不足或已过期\n  3. 密钥被禁用\n\n解决方案: \n  1. 登录火山引擎控制台开通模型服务\n  2. 检查账户状态和余额\n  3. 创建新的API密钥"
            elif response.status_code == 404:
                try:
                    error_detail = response.json()
                    detail_msg = error_detail.get('error', {}).get('message', '未知错误')
                except:
                    detail_msg = response_text[:200]
                return False, "", f"[ERR_API_002] API接口不存在\n\n位置: HTTP 404 Not Found\n原因: {detail_msg}\n\n解决方案: 请检查：\n  1. API地址是否正确\n  2. 模型名称是否正确: doubao-seed-2-0-lite-260215"
            elif response.status_code == 422:
                try:
                    error_detail = response.json()
                    detail_msg = error_detail.get('error', {}).get('message', '参数错误')
                    return False, "", f"[ERR_API_003] 请求参数验证失败\n\n位置: HTTP 422 Unprocessable Entity\n原因: {detail_msg}\n\n解决方案: 请检查请求参数格式是否正确"
                except:
                    return False, "", f"[ERR_API_004] 请求参数格式错误\n\n位置: HTTP 422 Unprocessable Entity\n原因: 请求体JSON格式不正确\n\n原始响应: {response_text[:200]}"
            elif response.status_code == 429:
                try:
                    error_detail = response.json()
                    detail_msg = error_detail.get('error', {}).get('message', '请求过于频繁')
                except:
                    detail_msg = response_text[:200]
                return False, "", f"[ERR_RATE_002] API请求频率超限\n\n位置: HTTP 429 Too Many Requests\n原因: {detail_msg}\n\n解决方案: 请稍后重试，建议每次请求间隔30秒以上"
            elif response.status_code == 500:
                try:
                    error_detail = response.json()
                    detail_msg = error_detail.get('error', {}).get('message', '服务器内部错误')
                except:
                    detail_msg = response_text[:200]
                return False, "", f"[ERR_SERVER_001] AI服务内部错误\n\n位置: HTTP 500 Internal Server Error\n原因: {detail_msg}\n\n解决方案: 请稍后重试，若问题持续请联系火山引擎技术支持"
            elif response.status_code == 503:
                try:
                    error_detail = response.json()
                    detail_msg = error_detail.get('error', {}).get('message', '服务暂时不可用')
                except:
                    detail_msg = response_text[:200]
                return False, "", f"[ERR_SERVER_002] AI服务暂时不可用\n\n位置: HTTP 503 Service Unavailable\n原因: {detail_msg}\n\n解决方案: 请稍后重试"
            else:
                return False, "", f"[ERR_API_005] API请求失败\n\n位置: HTTP {response.status_code}\n原因: 服务器返回错误状态码\n\n原始响应: {response_text[:200]}\n\n解决方案: 请稍后重试"
        except requests.exceptions.Timeout:
            return False, "", "[ERR_NET_001] API请求超时\n\n位置: requests.post() -> Timeout\n原因: 网络连接超时或服务器响应过慢\n\n解决方案: \n  1. 检查网络连接是否稳定\n  2. 稍后重试\n  3. 如持续超时可尝试使用代理"
        except requests.exceptions.ConnectionError:
            return False, "", "[ERR_NET_002] 网络连接失败\n\n位置: requests.post() -> ConnectionError\n原因: 无法连接到AI服务器，可能原因：\n  1. 网络断开\n  2. 防火墙阻止\n  3. DNS解析失败\n  4. 需要代理\n\n解决方案: \n  1. 检查网络连接\n  2. 检查防火墙设置\n  3. 配置代理（如需要）\n  4. 尝试运行网络诊断（设置页面）"
        except json.JSONDecodeError as e:
            return False, "", f"[ERR_API_006] JSON解析失败\n\n位置: response.json()\n异常: {str(e)}\n\n解决方案: 请稍后重试"
        except Exception as e:
            logger.error(f"AI优化异常: {e}")
            return False, "", f"[ERR_UNKNOWN_001] 未知错误\n\n位置: AIService.optimize_text()\n异常类型: {type(e).__name__}\n错误信息: {str(e)}\n\n解决方案: 请重试，若问题持续请联系技术支持"


# ==================== 主应用类 ====================
class AIDailyApp:
    VERSION = None
    UPDATE_SUMMARY = "系统优化"
    
    @classmethod
    def get_version(cls):
        if cls.VERSION is None:
            cls.VERSION = cls.generate_version(cls.UPDATE_SUMMARY)
        return cls.VERSION
    
    @classmethod
    def generate_version(cls, update_summary: str = '常规更新'):
        import shutil
        
        db = Database()
        today = datetime.now().strftime('%Y%m%d')
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        app_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        app_version_file = os.path.join(app_dir, 'data', 'version.json')
        app_db_path = os.path.join(app_dir, 'data', 'data.db')
        
        appdata_dir = os.path.join(os.environ.get('APPDATA', '.'), 'AIWorkDaily')
        appdata_version_file = os.path.join(appdata_dir, 'version.json')
        
        version_num = 1
        existing_version_code = None
        
        db_data = None
        if os.path.exists(app_db_path):
            try:
                temp_db = Database()
                db_data = temp_db.get_version_from_db()
                if db_data and db_data[1] == today:
                    version_num = db_data[2] + 1
                    existing_version_code = db_data[0]
            except:
                pass
        
        if not db_data or db_data[1] != today:
            if os.path.exists(app_version_file):
                try:
                    with open(app_version_file, 'r', encoding='utf-8') as f:
                        version_data = json.load(f)
                        if version_data.get('date') == today:
                            version_num = version_data.get('version', 1) + 1
                            existing_version_code = version_data.get('code')
                except:
                    pass
            elif os.path.exists(appdata_version_file):
                try:
                    with open(appdata_version_file, 'r', encoding='utf-8') as f:
                        version_data = json.load(f)
                        if version_data.get('date') == today:
                            version_num = version_data.get('version', 1) + 1
                            existing_version_code = version_data.get('code')
                except:
                    pass
        
        version_code = f"{today}V{version_num}"
        
        version_data = {
            'code': version_code,
            'date': today,
            'version': version_num,
            'update_time': now,
            'update_summary': update_summary
        }
        
        try:
            os.makedirs(os.path.join(app_dir, 'data'), exist_ok=True)
            os.makedirs(appdata_dir, exist_ok=True)
            
            with open(app_version_file, 'w', encoding='utf-8') as f:
                json.dump(version_data, f, ensure_ascii=False, indent=2)
            
            with open(appdata_version_file, 'w', encoding='utf-8') as f:
                json.dump(version_data, f, ensure_ascii=False, indent=2)
            
            db.save_version_to_db(version_code, today, version_num, update_summary)
            
            logger.info(f"版本号已更新: {version_code}, 更新内容: {update_summary}")
        except Exception as e:
            logger.error(f"版本号更新失败: {e}")
        
        return version_code
    
    def __init__(self):
        self.db = Database()
        self.ai_service = AIService()
        self.current_report_id = None
        self.unsaved_changes = False
        self.auto_save_enabled = True
        self.auto_save_timer = None
        self.version_history = []
        self.max_history_count = 50
        self.last_recorded_content = ''
        self.dialogs = []
        self.is_closing = False
        
        self.load_config()
        self.create_window()
        self.load_contacts()
        self.load_today_report()
        
        if self.auto_save_enabled:
            self.start_auto_save()
        
        logger.info(f"应用启动成功，版本: {self.get_version()}")
    
    def load_config(self):
        config_path = os.path.join(os.environ.get('APPDATA', '.'), 'AIWorkDaily', 'config.json')
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    if config.get('api_key'):
                        self.ai_service.set_api_key(config['api_key'])
                    self.auto_save_enabled = config.get('auto_save_enabled', True)
            except:
                self.auto_save_enabled = True
    
    def save_config(self):
        config_dir = os.path.join(os.environ.get('APPDATA', '.'), 'AIWorkDaily')
        os.makedirs(config_dir, exist_ok=True)
        config_path = os.path.join(config_dir, 'config.json')
        
        try:
            config = {}
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            
            config['auto_save_enabled'] = getattr(self, 'auto_save_enabled', True)
            
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
    
    def create_window(self):
        self.root = tk.Tk()
        self.root.title(f"AI工作日报 v{self.get_version()}")
        self.root.geometry("1200x800")
        self.root.minsize(1024, 768)
        
        # 顶部标题栏
        header = tk.Frame(self.root, bg='#409EFF', height=60)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        title_label = tk.Label(header, text="AI工作日报", font=('微软雅黑', 20, 'bold'), bg='#409EFF', fg='white')
        title_label.pack(pady=15)
        
        # 主容器
        main_container = tk.Frame(self.root)
        main_container.pack(fill='both', expand=True)
        
        # 左侧导航栏
        nav_frame = tk.Frame(main_container, bg='#f5f7fa', width=200)
        nav_frame.pack(side='left', fill='y')
        nav_frame.pack_propagate(False)
        
        self.nav_buttons = {}
        
        nav_items = [
            ("通讯录管理", 0),
            ("日报编辑", 1),
            ("历史记录", 2),
            ("设置", 3)
        ]
        
        for text, index in nav_items:
            btn = tk.Button(nav_frame, text=text, font=('微软雅黑', 12),
                          bg='white', relief='flat', cursor='hand2',
                          command=lambda i=index: self.switch_page(i))
            btn.pack(fill='x', pady=2, padx=10)
            self.nav_buttons[index] = btn
        
        # 初始化按钮状态
        self.update_nav_style(1)
        
        # 右侧内容区
        self.content_frame = tk.Frame(main_container, bg='white')
        self.content_frame.pack(side='right', fill='both', expand=True)
        
        # 创建各个页面
        self.pages = {}
        self.create_contact_page()
        self.create_editor_page()
        self.create_history_page()
        self.create_settings_page()
        
        # 默认显示编辑页面
        self.switch_page(1)
        
        # 状态栏
        self.status_bar = tk.Label(self.root, text="就绪", bd=1, relief='sunken', anchor='w')
        self.status_bar.pack(side='bottom', fill='x')
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def update_nav_style(self, active_index):
        for index, btn in self.nav_buttons.items():
            if index == active_index:
                btn.config(bg='#409EFF', fg='white')
            else:
                btn.config(bg='white', fg='#303133')
    
    def switch_page(self, index):
        self.update_nav_style(index)
        
        for page in self.pages.values():
            page.pack_forget()
        
        self.pages[index].pack(fill='both', expand=True)
        
        if index == 2:
            self.load_history()
    
    # ==================== 通讯录页面 ====================
    def create_contact_page(self):
        page = tk.Frame(self.content_frame, bg='white')
        
        # 标题
        title = tk.Label(page, text="通讯录管理", font=('微软雅黑', 18, 'bold'), bg='white')
        title.pack(anchor='w', pady=20, padx=20)
        
        # 工具栏
        toolbar = tk.Frame(page, bg='white')
        toolbar.pack(fill='x', padx=20, pady=(0, 10))
        
        tk.Label(toolbar, text="搜索:", bg='white').pack(side='left')
        
        self.contact_search = tk.Entry(toolbar, width=30)
        self.contact_search.pack(side='left', padx=5)
        self.contact_search.bind('<KeyRelease>', lambda e: self.search_contacts())
        
        tk.Button(toolbar, text="➕ 添加联系人", command=self.add_contact,
                 bg='#67C23A', fg='white', relief='flat').pack(side='left', padx=5)
        tk.Button(toolbar, text="🔄 刷新", command=self.load_contacts,
                 bg='#909399', fg='white', relief='flat').pack(side='left', padx=5)
        
        tk.Button(toolbar, text="📊 导出列表", command=self.export_contacts_to_xlsx,
                 bg='#409EFF', fg='white', relief='flat').pack(side='left', padx=5)
        
        # 表格
        table_frame = tk.Frame(page, bg='white')
        table_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        columns = ('ID', '姓名', '岗位')
        self.contact_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        self.contact_tree.heading('ID', text='ID')
        self.contact_tree.heading('姓名', text='姓名')
        self.contact_tree.heading('岗位', text='岗位')
        
        self.contact_tree.column('ID', width=80, anchor='center')
        self.contact_tree.column('姓名', width=200, anchor='center')
        self.contact_tree.column('岗位', width=250, anchor='center')
        
        scrollbar = ttk.Scrollbar(table_frame, orient='vertical', command=self.contact_tree.yview)
        self.contact_tree.configure(yscrollcommand=scrollbar.set)
        
        self.contact_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        self.contact_tree.bind('<Double-Button-1>', self.on_contact_double_click)
        
        self.create_contact_context_menu()
        
        self.pages[0] = page
    
    def load_contacts(self, search=''):
        for item in self.contact_tree.get_children():
            self.contact_tree.delete(item)
        
        contacts = self.db.get_contacts(search)
        
        for contact in contacts:
            self.contact_tree.insert('', 'end', values=(
                contact[0], contact[1], contact[2] or ''
            ), tags=(contact[0],))
        
        self.status_bar.config(text=f"已加载 {len(contacts)} 个联系人")
    
    def refresh_contact_buttons(self):
        pass
    
    def search_contacts(self):
        search = self.contact_search.get().strip()
        self.load_contacts(search)
    
    def export_contacts_to_xlsx(self):
        from tkinter import filedialog
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            messagebox.showwarning("缺少依赖", "请先安装 openpyxl 库：\npip install openpyxl")
            return
        
        contacts = self.db.get_contacts()
        
        if not contacts:
            messagebox.showwarning("警告", "没有可导出的通讯录！")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
            initialfile=f"通讯录_{datetime.now().strftime('%Y%m%d')}.xlsx"
        )
        
        if filepath:
            try:
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "通讯录"
                
                headers = ['序号', '姓名', '岗位', '创建时间', '更新时间']
                ws.append(headers)
                
                for col in ws.columns:
                    col[0].font = Font(bold=True)
                    col[0].alignment = Alignment(horizontal='center')
                
                for contact in contacts:
                    ws.append([
                        contact[0],
                        contact[1],
                        contact[2] or '未设置',
                        contact[3] if len(contact) > 3 else '',
                        contact[4] if len(contact) > 4 else ''
                    ])
                
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 30)
                    ws.column_dimensions[column_letter].width = adjusted_width
                
                wb.save(filepath)
                messagebox.showinfo("成功", f"通讯录已导出到：\n{filepath}")
                logger.info(f"通讯录导出成功: {filepath}")
            except Exception as e:
                messagebox.showerror("导出失败", f"导出时发生错误：\n{str(e)}")
                logger.error(f"通讯录导出失败: {e}")
    
    def create_contact_context_menu(self):
        self.contact_menu = tk.Menu(self.contact_tree, tearoff=0, font=('微软雅黑', 10))
        self.contact_menu.add_command(label="查看详情", command=self.view_contact_from_menu)
        self.contact_menu.add_command(label="编辑", command=self.edit_contact_from_menu)
        self.contact_menu.add_separator()
        self.contact_menu.add_command(label="删除", command=self.delete_contact_from_menu)
        self.contact_tree.bind("<Button-3>", self.show_contact_menu)
    
    def show_contact_menu(self, event):
        item = self.contact_tree.identify_row(event.y)
        if item:
            self.contact_tree.selection_set(item)
            self.contact_menu.post(event.x_root, event.y_root)
    
    def view_contact_from_menu(self):
        selection = self.contact_tree.selection()
        if selection:
            item = self.contact_tree.item(selection[0])
            contact_id = item['tags'][0]
            self.view_contact(contact_id)
    
    def edit_contact_from_menu(self):
        selection = self.contact_tree.selection()
        if selection:
            item = self.contact_tree.item(selection[0])
            contact_id = item['tags'][0]
            self.edit_contact(contact_id)
    
    def delete_contact_from_menu(self):
        selection = self.contact_tree.selection()
        if selection:
            item = self.contact_tree.item(selection[0])
            contact_id = item['tags'][0]
            self.delete_contact(contact_id)
    
    def on_contact_double_click(self, event):
        item = self.contact_tree.identify_row(event.y)
        if item:
            self.contact_tree.selection_set(item)
            item_data = self.contact_tree.item(item)
            contact_id = item_data['tags'][0]
            self.view_contact(contact_id)
    
    def view_contact(self, contact_id):
        contacts = self.db.get_contacts()
        contact = next((c for c in contacts if c[0] == contact_id), None)
        
        if contact:
            ContactDetailDialog(self.root, "联系人详情", contact[1], contact[2], contact[3], contact[4])
    
    def add_contact(self):
        dialog = ContactDialog(self.root, "添加联系人")
        if dialog.result:
            name, position = dialog.result
            self.db.add_contact(name, position)
            self.load_contacts()
            messagebox.showinfo("成功", "联系人添加成功！")
    
    def edit_contact(self, contact_id):
        contacts = self.db.get_contacts()
        contact = next((c for c in contacts if c[0] == contact_id), None)
        
        if contact:
            dialog = ContactDialog(self.root, "编辑联系人", contact[1], contact[2])
            if dialog.result:
                name, position = dialog.result
                self.db.update_contact(contact_id, name, position)
                self.load_contacts()
                messagebox.showinfo("成功", "联系人更新成功！")
    
    def delete_contact(self, contact_id):
        if messagebox.askyesno("确认删除", "确定要删除该联系人吗？"):
            self.db.delete_contact(contact_id)
            self.load_contacts()
            messagebox.showinfo("成功", "联系人已删除！")
    
    # ==================== 日报编辑页面 ====================
    def create_editor_page(self):
        page = tk.Frame(self.content_frame, bg='white')
        
        # 标题
        title = tk.Label(page, text="日报编辑", font=('微软雅黑', 18, 'bold'), bg='white')
        title.pack(anchor='w', pady=20, padx=20)
        
        # 工具栏
        toolbar = tk.Frame(page, bg='white')
        toolbar.pack(fill='x', padx=20, pady=(0, 10))
        
        tk.Label(toolbar, text="日期:", bg='white').pack(side='left')
        
        self.date_input = tk.Entry(toolbar, width=20)
        self.date_input.pack(side='left', padx=5)
        
        tk.Label(toolbar, text="汇报人:", bg='white').pack(side='left', padx=(20, 5))
        
        self.reporter_combo = ttk.Combobox(toolbar, width=25, state='readonly')
        self.reporter_combo.pack(side='left', padx=5)
        self.reporter_combo.bind('<<ComboboxSelected>>', self.on_reporter_changed)
        
        self.refresh_reporter_btn = tk.Button(
            toolbar, text="🔄 刷新汇报人", 
            command=self.refresh_reporter_list,
            bg='#909399', fg='white', relief='flat', padx=10
        )
        self.refresh_reporter_btn.pack(side='left', padx=10)
        
        toolbar.pack(fill='x', padx=20, pady=(0, 10))
        
        # 格式工具栏
        format_toolbar = tk.Frame(page, bg='#f5f7fa')
        format_toolbar.pack(fill='x', padx=20)
        
        tk.Button(format_toolbar, text="B", font=('Arial', 10, 'bold'), width=3,
                 command=lambda: self.apply_format('bold')).pack(side='left', padx=2)
        tk.Button(format_toolbar, text="I", font=('Arial', 10, 'italic'), width=3,
                 command=lambda: self.apply_format('italic')).pack(side='left', padx=2)
        tk.Button(format_toolbar, text="U", font=('Arial', 10, 'underline'), width=3,
                 command=lambda: self.apply_format('underline')).pack(side='left', padx=2)
        
        tk.Label(format_toolbar, text="  ").pack(side='left')
        
        tk.Button(format_toolbar, text="• 列表", width=8,
                 command=lambda: self.apply_format('list')).pack(side='left', padx=2)
        tk.Button(format_toolbar, text="1. 列表", width=8,
                 command=lambda: self.apply_format('ordered_list')).pack(side='left', padx=2)
        
        format_toolbar.pack(fill='x', padx=20, pady=(0, 10))
        
        # 编辑区域
        self.editor = scrolledtext.ScrolledText(page, font=('微软雅黑', 11), wrap='word')
        self.editor.pack(fill='both', expand=True, padx=20, pady=10)
        self.editor.bind('<<Modified>>', self.on_content_changed)
        
        # 底部按钮
        bottom_bar = tk.Frame(page, bg='white')
        bottom_bar.pack(fill='x', padx=20, pady=10)
        
        self.save_status = tk.Label(bottom_bar, text="已保存", fg='#67C23A', bg='white')
        self.save_status.pack(side='left')
        
        self.last_save_time = tk.Label(bottom_bar, text="", fg='#909399', bg='white', padx=20)
        self.last_save_time.pack(side='left')
        
        tk.Button(bottom_bar, text="💾保存", command=self.save_report,
                 bg='#409EFF', fg='white', relief='flat', padx=20).pack(side='right', padx=5)
        
        tk.Button(bottom_bar, text="✨AI优化", command=self.optimize_with_ai,
                 bg='#67C23A', fg='white', relief='flat', padx=20).pack(side='right', padx=5)
        
        tk.Button(bottom_bar, text="📜历史版本", command=self.show_version_history,
                 bg='#909399', fg='white', relief='flat', padx=20).pack(side='right', padx=5)
        
        tk.Button(bottom_bar, text="📄导出TXT", command=self.export_report_to_txt,
                 bg='#E6A23C', fg='white', relief='flat', padx=20).pack(side='right', padx=5)
        
        self.pages[1] = page
    
    def load_today_report(self):
        today = self.format_date_chinese()
        self.date_input.delete(0, 'end')
        self.date_input.insert(0, today)
        
        self.update_reporter_combo()
        
        report = self.db.get_report_by_date(today)
        
        if report:
            self.current_report_id = report[0]
            
            # 设置汇报人
            if report[2]:
                combo_values = self.reporter_combo['values']
                for i, val in enumerate(combo_values):
                    if report[2] in val:
                        self.reporter_combo.current(i)
                        break
            
            self.editor.delete('1.0', 'end')
            self.editor.insert('1.0', report[4] or '')
        else:
            self.current_report_id = None
            self.editor.delete('1.0', 'end')
        
        self.unsaved_changes = False
        self.update_editor_status()
    
    def get_contact_list(self):
        return self.db.get_contacts()
    
    def update_reporter_combo(self):
        contacts = self.get_contact_list()
        items = ['请选择汇报人...']
        items.extend([f"{c[1]} ({c[2] or '未设置岗位'})" for c in contacts])
        
        self.reporter_combo['values'] = items
        if items:
            self.reporter_combo.current(0)
    
    def refresh_reporter_list(self):
        """刷新汇报人列表"""
        original_text = self.refresh_reporter_btn.cget('text')
        
        self.refresh_reporter_btn.config(text="加载中...", bg='#E6A23C', state='disabled')
        self.status_bar.config(text="正在刷新汇报人列表...")
        
        def do_refresh():
            contacts = self.db.get_contacts()
            
            def update_ui():
                items = ['请选择汇报人...']
                items.extend([f"{c[1]} ({c[2] or '未设置岗位'})" for c in contacts])
                
                current_selection = self.reporter_combo.get()
                self.reporter_combo['values'] = items
                
                if current_selection and current_selection in items:
                    index = items.index(current_selection)
                    self.reporter_combo.current(index)
                else:
                    self.reporter_combo.current(0)
                
                self.refresh_reporter_btn.config(text=original_text, bg='#909399', state='normal')
                self.status_bar.config(text=f"汇报人列表已更新，共 {len(contacts)} 人")
                
                self.save_status.config(text="刷新成功", fg='#67C23A')
                self.root.after(1500, lambda: self.save_status.config(
                    text="未保存" if self.unsaved_changes else "已保存",
                    fg='#E6A23C' if self.unsaved_changes else '#67C23A'
                ))
            
            self.root.after(0, update_ui)
        
        thread = threading.Thread(target=do_refresh, daemon=True)
        thread.start()
    
    def on_reporter_changed(self, event=None):
        index = self.reporter_combo.current()
        if index > 0:
            contacts = self.get_contact_list()
            if index - 1 < len(contacts):
                contact = contacts[index - 1]
                reporter_text = f"汇报人：{contact[1]} ({contact[2] or '未设置岗位'})"
                
                first_line = self.editor.get('1.0', '2.0').strip()
                
                if first_line.startswith('汇报人：'):
                    lines = self.editor.get('1.0', 'end').split('\n')
                    lines[0] = reporter_text
                    self.editor.delete('1.0', 'end')
                    self.editor.insert('1.0', '\n'.join(lines))
                else:
                    content = self.editor.get('1.0', 'end')
                    self.editor.delete('1.0', 'end')
                    self.editor.insert('1.0', reporter_text + '\n\n' + content)
                
                self.on_content_changed()
    
    def format_date_chinese(self, date=None):
        if date is None:
            date = datetime.now()
        return f"{date.year}年{date.month:02d}月{date.day:02d}日"
    
    def on_content_changed(self, event=None):
        self.unsaved_changes = True
        self.update_editor_status()
        
        current_content = self.editor.get('1.0', 'end').strip()
        if current_content != self.last_recorded_content and current_content:
            self.record_version(current_content)
            self.last_recorded_content = current_content
        
        self.editor.edit_modified(False)
    
    def record_version(self, content):
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        content_preview = content[:100] + '...' if len(content) > 100 else content
        
        self.version_history.append({
            'timestamp': timestamp,
            'content': content,
            'preview': content_preview
        })
        
        if len(self.version_history) > self.max_history_count:
            self.version_history.pop(0)
    
    def rollback_to_version(self, version_index):
        if 0 <= version_index < len(self.version_history):
            version = self.version_history[version_index]
            result = messagebox.askyesno(
                "确认回退",
                f"确定要回退到以下版本吗？\n\n"
                f"时间：{version['timestamp']}\n"
                f"内容预览：{version['preview']}\n\n"
                f"⚠️ 当前编辑的内容将会被覆盖！",
                icon='warning'
            )
            if result:
                self.editor.delete('1.0', 'end')
                self.editor.insert('1.0', version['content'])
                self.unsaved_changes = True
                self.update_editor_status()
                messagebox.showinfo("成功", "已回退到历史版本")
                logger.info(f"已回退到版本: {version['timestamp']}")
    
    def show_version_history(self):
        if not self.version_history:
            messagebox.showinfo("历史版本", "暂无版本历史记录")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("历史版本")
        dialog.geometry("600x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        self.dialogs.append(dialog)
        
        def on_dialog_close():
            if dialog in self.dialogs:
                self.dialogs.remove(dialog)
            dialog.destroy()
        
        dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
        
        tk.Label(dialog, text="选择要回退的版本：", font=('微软雅黑', 12)).pack(pady=10)
        
        list_frame = tk.Frame(dialog)
        list_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side='right', fill='y')
        
        version_list = tk.Listbox(list_frame, font=('微软雅黑', 10), yscrollcommand=scrollbar.set)
        version_list.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=version_list.yview)
        
        for i, version in enumerate(reversed(self.version_history)):
            version_list.insert('end', f"{version['timestamp']} - {version['preview'][:50]}...")
        
        def on_select():
            selection = version_list.curselection()
            if selection:
                actual_index = len(self.version_history) - 1 - selection[0]
                self.rollback_to_version(actual_index)
            on_dialog_close()
        
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="确认回退", command=on_select, 
                 bg='#409EFF', fg='white', relief='flat', padx=20).pack(side='left', padx=5)
        tk.Button(btn_frame, text="取消", command=on_dialog_close,
                 bg='#909399', fg='white', relief='flat', padx=20).pack(side='left', padx=5)
    
    def update_editor_status(self):
        if self.unsaved_changes:
            self.save_status.config(text="未保存", fg='#E6A23C')
        else:
            self.save_status.config(text="已保存", fg='#67C23A')
    
    def apply_format(self, format_type):
        try:
            if format_type == 'bold':
                current_tags = self.editor.tag_names("sel.first")
                if 'bold' in current_tags:
                    self.editor.tag_remove('bold', "sel.first", "sel.last")
                else:
                    self.editor.tag_add('bold', "sel.first", "sel.last")
                    self.editor.tag_config('bold', font=('微软雅黑', 11, 'bold'))
            
            elif format_type == 'italic':
                current_tags = self.editor.tag_names("sel.first")
                if 'italic' in current_tags:
                    self.editor.tag_remove('italic', "sel.first", "sel.last")
                else:
                    self.editor.tag_add('italic', "sel.first", "sel.last")
                    self.editor.tag_config('italic', font=('微软雅黑', 11, 'italic'))
            
            elif format_type == 'underline':
                current_tags = self.editor.tag_names("sel.first")
                if 'underline' in current_tags:
                    self.editor.tag_remove('underline', "sel.first", "sel.last")
                else:
                    self.editor.tag_add('underline', "sel.first", "sel.last")
                    self.editor.tag_config('underline', underline=True)
            
            elif format_type == 'list':
                self.editor.insert('insert', '\n• ')
            
            elif format_type == 'ordered_list':
                self.insert_ordered_list()
        
        except tk.TclError:
            pass
    
    def insert_ordered_list(self):
        content = self.editor.get('1.0', 'end')
        lines = content.split('\n')
        
        last_number = 0
        for line in lines:
            if line.strip().startswith(('1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.')):
                num = int(line.strip().split('.')[0])
                if num > last_number:
                    last_number = num
        
        next_number = last_number + 1
        self.editor.insert('insert', f'\n{next_number}. ')
    
    def save_report(self, show_message=True):
        date = self.date_input.get().strip()
        content = self.editor.get('1.0', 'end').strip()
        
        if not date:
            if show_message:
                messagebox.showwarning("警告", "请填写日期！")
            return
        
        index = self.reporter_combo.current()
        reporter_name = ''
        reporter_position = ''
        
        if index > 0:
            contacts = self.get_contact_list()
            if index - 1 < len(contacts):
                contact = contacts[index - 1]
                reporter_name = contact[1]
                reporter_position = contact[2] or ''
        
        if self.current_report_id:
            self.db.update_report(
                self.current_report_id,
                report_date=date,
                reporter_name=reporter_name,
                reporter_position=reporter_position,
                content=content
            )
        else:
            report_id = self.db.add_report(date, reporter_name, reporter_position, content)
            self.current_report_id = report_id
        
        self.saved_content = content
        self.unsaved_changes = False
        self.update_editor_status()
        self.update_save_time()
        
        if show_message:
            self.status_bar.config(text="日报已保存")
            messagebox.showinfo("成功", "日报保存成功！")
        else:
            self.status_bar.config(text="日报已自动保存")
            logger.info("日报自动保存成功")
    
    def update_save_time(self):
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.last_save_time.config(text=f"上次保存时间: {now}")
    
    def start_auto_save(self):
        if self.auto_save_timer:
            return
        self.auto_save_timer = self.root.after(30000, self.auto_save_loop)
    
    def stop_auto_save(self):
        if self.auto_save_timer:
            self.root.after_cancel(self.auto_save_timer)
            self.auto_save_timer = None
    
    def auto_save_loop(self):
        if self.auto_save_enabled and self.unsaved_changes:
            self.save_report(show_message=False)
        self.auto_save_timer = self.root.after(30000, self.auto_save_loop)
    
    def export_report_to_txt(self):
        from tkinter import filedialog
        
        date = self.date_input.get().strip()
        content = self.editor.get('1.0', 'end').strip()
        
        index = self.reporter_combo.current()
        reporter_name = ''
        if index > 0:
            contacts = self.get_contact_list()
            if index - 1 < len(contacts):
                reporter_name = contacts[index - 1][1]
        
        if not content:
            messagebox.showwarning("警告", "没有可导出的内容！")
            return
        
        default_filename = f"日报_{date}_{reporter_name}.txt"
        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            initialfile=default_filename
        )
        
        if filepath:
            try:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(f"日期：{date}\n")
                    f.write(f"汇报人：{reporter_name}\n")
                    f.write("=" * 50 + "\n\n")
                    f.write(content)
                
                messagebox.showinfo("成功", f"日报已导出到：\n{filepath}")
                logger.info(f"日报导出成功: {filepath}")
            except Exception as e:
                messagebox.showerror("导出失败", f"导出时发生错误：\n{str(e)}")
                logger.error(f"日报导出失败: {e}")
    
    # ==================== AI优化 ====================
    def optimize_with_ai(self):
        content = self.editor.get('1.0', 'end').strip()
        
        if not content:
            messagebox.showwarning("警告", "请先输入日报内容！")
            return
        
        if not self.ai_service.is_configured():
            messagebox.showwarning("警告", "请先在设置页面配置API密钥！")
            return
        
        self.status_bar.config(text="AI正在优化中，请稍候...")
        self.save_status.config(text="AI优化中...")
        
        def ai_worker():
            success, result, error = self.ai_service.optimize_text(content)
            
            self.root.after(0, lambda: self.status_bar.config(text="就绪"))
            
            if success:
                self.root.after(0, lambda: self.save_status.config(text="已保存"))
                self.root.after(0, lambda: self.show_ai_result(content, result))
            else:
                self.root.after(0, lambda: self.save_status.config(text="未保存"))
                self.root.after(0, lambda: self.show_ai_error(error))
        
        thread = threading.Thread(target=ai_worker, daemon=True)
        thread.start()
    
    def show_ai_error(self, error_message):
        dialog = tk.Toplevel(self.root)
        dialog.title("AI优化失败")
        dialog.geometry("650x550")
        dialog.transient(self.root)
        dialog.grab_set()
        
        self.dialogs.append(dialog)
        
        def on_dialog_close():
            if dialog in self.dialogs:
                self.dialogs.remove(dialog)
            dialog.destroy()
        
        dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
        
        main_frame = tk.Frame(dialog, bg='white')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        error_header = tk.Frame(main_frame, bg='#F56C6C', pady=10)
        error_header.pack(fill='x')
        tk.Label(error_header, text="❌ AI优化失败", font=('微软雅黑', 14, 'bold'), 
                fg='white', bg='#F56C6C').pack()
        
        text_frame = tk.Frame(main_frame, bg='white')
        text_frame.pack(fill='both', expand=True, pady=15)
        
        scrollbar_y = tk.Scrollbar(text_frame, orient='vertical')
        scrollbar_y.pack(side='right', fill='y')
        
        scrollbar_x = tk.Scrollbar(text_frame, orient='horizontal')
        scrollbar_x.pack(side='bottom', fill='x')
        
        text_widget = tk.Text(
            text_frame, 
            font=('微软雅黑', 10),
            wrap='none',
            bg='#f8f9fa',
            fg='#303133',
            insertbackground='#303133',
            padx=10,
            pady=10,
            xscrollcommand=scrollbar_x.set,
            yscrollcommand=scrollbar_y.set
        )
        text_widget.pack(fill='both', expand=True)
        
        scrollbar_y.config(command=text_widget.yview)
        scrollbar_x.config(command=text_widget.xview)
        
        text_widget.insert('1.0', error_message)
        text_widget.config(state='disabled')
        
        btn_frame = tk.Frame(main_frame, bg='white')
        btn_frame.pack(pady=10)
        
        def go_to_settings():
            on_dialog_close()
            self.switch_page(3)
        
        tk.Button(btn_frame, text="前往设置", command=go_to_settings,
                 bg='#409EFF', fg='white', relief='flat', padx=15).pack(side='left', padx=5)
        
        tk.Button(btn_frame, text="查看帮助", command=self.show_api_help,
                 bg='#909399', fg='white', relief='flat', padx=15).pack(side='left', padx=5)
        
        tk.Button(btn_frame, text="关闭", command=on_dialog_close,
                 bg='#67C23A', fg='white', relief='flat', padx=20).pack(side='left', padx=20)
    
    def show_ai_result(self, original, optimized):
        if hasattr(self, 'ai_result_dialog') and self.ai_result_dialog and self.ai_result_dialog.dialog.winfo_exists():
            self.ai_result_dialog.dialog.lift()
            return
        
        dialog = AIResultDialog(self.root, original, optimized)
        self.ai_result_dialog = dialog
        self.dialogs.append(dialog.dialog)
        
        original_destroy = dialog.dialog.destroy
        def new_destroy():
            if dialog.dialog in self.dialogs:
                self.dialogs.remove(dialog.dialog)
            self.ai_result_dialog = None
            original_destroy()
        
        dialog.dialog.destroy = new_destroy
        dialog.dialog.protocol("WM_DELETE_WINDOW", new_destroy)
        
        self.root.wait_window(dialog.dialog)
        
        if dialog.result:
            self.editor.delete('1.0', 'end')
            self.editor.insert('1.0', dialog.result)
            self.on_content_changed()
    
    # ==================== 历史记录页面 ====================
    def create_history_page(self):
        page = tk.Frame(self.content_frame, bg='white')
        
        title = tk.Label(page, text="历史记录", font=('微软雅黑', 18, 'bold'), bg='white')
        title.pack(anchor='w', pady=20, padx=20)
        
        toolbar = tk.Frame(page, bg='white')
        toolbar.pack(fill='x', padx=20, pady=(0, 10))
        
        tk.Label(toolbar, text="搜索:", bg='white').pack(side='left')
        
        self.history_search = tk.Entry(toolbar, width=30)
        self.history_search.pack(side='left', padx=5)
        self.history_search.bind('<KeyRelease>', lambda e: self.load_history())
        
        tk.Button(toolbar, text="🔄 刷新", command=self.load_history,
                 bg='#909399', fg='white', relief='flat').pack(side='left', padx=5)
        
        tk.Button(toolbar, text="📊 导出列表", command=self.export_history_to_xlsx,
                 bg='#409EFF', fg='white', relief='flat').pack(side='left', padx=5)
        
        # 列表
        list_frame = tk.Frame(page, bg='white')
        list_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        columns = ('日期', '汇报人')
        self.history_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.history_tree.heading('日期', text='日期')
        self.history_tree.heading('汇报人', text='汇报人')
        
        self.history_tree.column('日期', width=250, anchor='center')
        self.history_tree.column('汇报人', width=280, anchor='center')
        
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        
        self.history_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        self.history_tree.bind('<Double-Button-1>', self.on_history_double_click)
        self.create_history_context_menu()
        
        self.pages[2] = page
    
    def load_history(self):
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        search = self.history_search.get().strip()
        reports = self.db.get_reports(search)
        
        for report in reports:
            self.history_tree.insert('', 'end', values=(
                report[1], report[2] or '未设置汇报人'
            ), tags=(report[0],))
        
        self.status_bar.config(text=f"已加载 {len(reports)} 条历史记录")
    
    def export_history_to_xlsx(self):
        from tkinter import filedialog
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            messagebox.showwarning("缺少依赖", "请先安装 openpyxl 库：\npip install openpyxl")
            return
        
        reports = self.db.get_reports()
        
        if not reports:
            messagebox.showwarning("警告", "没有可导出的历史记录！")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
            initialfile=f"历史记录_{datetime.now().strftime('%Y%m%d')}.xlsx"
        )
        
        if filepath:
            try:
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "历史记录"
                
                headers = ['日期', '汇报人', '岗位', '内容', '创建时间', '更新时间']
                ws.append(headers)
                
                for col in ws.columns:
                    col[0].font = Font(bold=True)
                    col[0].alignment = Alignment(horizontal='center')
                
                for report in reports:
                    content_preview = report[4][:50] + '...' if report[4] and len(report[4]) > 50 else (report[4] or '')
                    ws.append([
                        report[1],
                        report[2] or '未设置',
                        report[3] or '未设置',
                        content_preview,
                        report[5] if len(report) > 5 else '',
                        report[6] if len(report) > 6 else ''
                    ])
                
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[column_letter].width = adjusted_width
                
                wb.save(filepath)
                messagebox.showinfo("成功", f"历史记录已导出到：\n{filepath}")
                logger.info(f"历史记录导出成功: {filepath}")
            except Exception as e:
                messagebox.showerror("导出失败", f"导出时发生错误：\n{str(e)}")
                logger.error(f"历史记录导出失败: {e}")
    
    def on_history_double_click(self, event):
        selection = self.history_tree.selection()
        if selection:
            item = self.history_tree.item(selection[0])
            report_id = item['tags'][0]
            
            reports = self.db.get_reports()
            report = next((r for r in reports if r[0] == report_id), None)
            
            if report:
                self.switch_page(1)
                
                self.current_report_id = report[0]
                self.date_input.delete(0, 'end')
                self.date_input.insert(0, report[1])
                
                if report[2]:
                    for i, contact in enumerate(self.get_contact_list()):
                        if contact[1] == report[2]:
                            self.reporter_combo.current(i + 1)
                            break
                
                self.editor.delete('1.0', 'end')
                self.editor.insert('1.0', report[4] or '')
                
                self.unsaved_changes = False
                self.update_editor_status()
    
    def create_history_context_menu(self):
        self.history_menu = tk.Menu(self.history_tree, tearoff=0, font=('微软雅黑', 10))
        self.history_menu.add_command(label="查看", command=self.view_report_from_menu)
        self.history_menu.add_command(label="编辑", command=self.edit_report_from_menu)
        self.history_menu.add_separator()
        self.history_menu.add_command(label="删除", command=self.delete_report_from_menu)
        self.history_tree.bind("<Button-3>", self.show_history_menu)
    
    def show_history_menu(self, event):
        item = self.history_tree.identify_row(event.y)
        if item:
            self.history_tree.selection_set(item)
            self.history_menu.post(event.x_root, event.y_root)
    
    def view_report_from_menu(self):
        selection = self.history_tree.selection()
        if selection:
            item = self.history_tree.item(selection[0])
            report_id = item['tags'][0]
            self.view_report(report_id)
    
    def edit_report_from_menu(self):
        selection = self.history_tree.selection()
        if selection:
            item = self.history_tree.item(selection[0])
            report_id = item['tags'][0]
            self.load_report_for_edit(report_id)
    
    def delete_report_from_menu(self):
        selection = self.history_tree.selection()
        if selection:
            item = self.history_tree.item(selection[0])
            report_id = item['tags'][0]
            self.delete_report(report_id)
    
    def view_report(self, report_id):
        reports = self.db.get_reports()
        report = next((r for r in reports if r[0] == report_id), None)
        
        if report:
            ReportDetailDialog(self.root, "日报详情", report)
    
    def load_report_for_edit(self, report_id):
        reports = self.db.get_reports()
        report = next((r for r in reports if r[0] == report_id), None)
        
        if report:
            self.switch_page(1)
            
            self.current_report_id = report[0]
            self.date_input.delete(0, 'end')
            self.date_input.insert(0, report[1])
            
            if report[2]:
                for i, contact in enumerate(self.get_contact_list()):
                    if contact[1] == report[2]:
                        self.reporter_combo.current(i + 1)
                        break
            
            self.editor.delete('1.0', 'end')
            self.editor.insert('1.0', report[4] or '')
            
            self.unsaved_changes = False
            self.update_editor_status()
    
    def delete_report(self, report_id):
        if messagebox.askyesno("确认删除", "确定要删除该日报吗？"):
            self.db.delete_report(report_id)
            self.load_history()
            messagebox.showinfo("成功", "日报已删除！")
    
    # ==================== 设置页面 ====================
    def create_settings_page(self):
        page = tk.Frame(self.content_frame, bg='white')
        
        title = tk.Label(page, text="设置", font=('微软雅黑', 18, 'bold'), bg='white')
        title.pack(anchor='w', pady=20, padx=20)
        
        api_frame = tk.LabelFrame(page, text="AI API 设置", font=('微软雅黑', 12), bg='white', padx=20, pady=20)
        api_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Label(api_frame, text="火山引擎方舟API密钥:", bg='white', font=('微软雅黑', 10)).pack(anchor='w')
        
        api_key_input_frame = tk.Frame(api_frame, bg='white')
        api_key_input_frame.pack(fill='x', pady=10)
        
        self.api_key_input = tk.Entry(api_key_input_frame, width=50, show='*', font=('微软雅黑', 10))
        self.api_key_input.pack(side='left', padx=10)
        
        self.api_key_visible = tk.BooleanVar(value=False)
        
        def toggle_visibility():
            if self.api_key_visible.get():
                self.api_key_input.config(show='')
            else:
                self.api_key_input.config(show='*')
        
        tk.Checkbutton(api_key_input_frame, text="显示", variable=self.api_key_visible, 
                      command=toggle_visibility, bg='white', activebackground='white').pack(side='left')
        
        tk.Button(api_key_input_frame, text="验证密钥", command=self.validate_and_test_api,
                 bg='#409EFF', fg='white', relief='flat', padx=15).pack(side='left', padx=(20, 10))
        
        self.api_status_label = tk.Label(api_frame, text="状态: 未验证", fg='#909399', bg='white', font=('微软雅黑', 9))
        self.api_status_label.pack(anchor='w', pady=5)
        
        model_info = tk.Label(api_frame, text="当前使用模型: doubao-seed-2-0-lite-260215", 
                            fg='#606266', bg='white', font=('微软雅黑', 9))
        model_info.pack(anchor='w', pady=2)
        
        api_hint = tk.Label(api_frame, text="提示: 访问火山引擎开放平台(https://www.volcengine.com/docs/82379)申请API密钥",
                           fg='#909399', bg='white', font=('微软雅黑', 9))
        api_hint.pack(anchor='w', pady=(10, 0))
        
        help_btn = tk.Button(api_frame, text="查看帮助", command=self.show_api_help,
                           bg='#909399', fg='white', relief='flat', padx=10)
        help_btn.pack(anchor='e', pady=(10, 0))
        
        autosave_frame = tk.LabelFrame(page, text="自动保存设置", font=('微软雅黑', 12), bg='white', padx=20, pady=20)
        autosave_frame.pack(fill='x', padx=20, pady=10)
        
        autosave_switch_frame = tk.Frame(autosave_frame, bg='white')
        autosave_switch_frame.pack(fill='x')
        
        tk.Label(autosave_switch_frame, text="启用自动保存:", bg='white', font=('微软雅黑', 10)).pack(side='left')
        
        self.auto_save_var = tk.BooleanVar(value=True)
        
        def on_auto_save_toggle():
            self.auto_save_enabled = self.auto_save_var.get()
            self.save_config()
            if self.auto_save_enabled:
                self.start_auto_save()
            else:
                self.stop_auto_save()
        
        autosave_switch = tk.Checkbutton(
            autosave_switch_frame, 
            variable=self.auto_save_var,
            command=on_auto_save_toggle,
            bg='white',
            activebackground='white'
        )
        autosave_switch.pack(side='left', padx=10)
        
        autosave_hint = tk.Label(autosave_frame, text="启用后，应用会自动每30秒保存一次日报内容，防止数据丢失",
                                 fg='#909399', bg='white', font=('微软雅黑', 9))
        autosave_hint.pack(anchor='w', pady=(10, 0))
        
        # 关于
        about_frame = tk.LabelFrame(page, text="关于", font=('微软雅黑', 12), bg='white', padx=20, pady=20)
        about_frame.pack(fill='x', padx=20, pady=10)
        
        version_text = f"AI工作日报 v{self.get_version()}"
        about_label = tk.Label(about_frame, text=version_text,
                             fg='#409EFF', bg='white', font=('微软雅黑', 14, 'bold'))
        about_label.pack(anchor='w', pady=(0, 10))
        
        about_text = tk.Label(about_frame, text="一款智能工作日报管理工具\n帮助您高效记录和整理工作内容",
                             fg='#606266', bg='white', font=('微软雅黑', 10), justify='left')
        about_text.pack(anchor='w')
        
        self.pages[3] = page
    
    def validate_and_test_api(self):
        api_key = self.api_key_input.get().strip()
        
        if not api_key:
            messagebox.showwarning("警告", "请输入API密钥！")
            return
        
        config_dir = os.path.join(os.environ.get('APPDATA', '.'), 'AIWorkDaily')
        os.makedirs(config_dir, exist_ok=True)
        config_path = os.path.join(config_dir, 'config.json')
        
        try:
            config = {}
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            
            config['api_key'] = api_key
            
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            self.ai_service.set_api_key(api_key)
            
            self.status_bar.config(text="正在验证API密钥...")
            self.api_status_label.config(text="状态: 验证中...", fg='#E6A23C')
            
            def validate_worker():
                success, error_type, error_detail, solution = self.ai_service.validate_api_key()
                
                self.root.after(0, lambda: self.status_bar.config(text="就绪"))
                
                if success:
                    self.root.after(0, lambda: self.api_status_label.config(text="状态: ✓ 已验证", fg='#67C23A'))
                    self.root.after(0, lambda: messagebox.showinfo("验证成功", "API密钥验证通过！\n\n您现在可以使用AI优化功能了。"))
                else:
                    self.root.after(0, lambda: self.api_status_label.config(text="状态: ✗ 验证失败", fg='#F56C6C'))
                    self.root.after(0, lambda: self.show_validation_error_dialog(error_type, error_detail, solution))
            
            thread = threading.Thread(target=validate_worker, daemon=True)
            thread.start()
            
        except Exception as e:
            messagebox.showerror("错误", f"保存API密钥失败：{str(e)}")
    
    def show_validation_error_dialog(self, error_type, error_detail, solution):
        dialog = tk.Toplevel(self.root)
        dialog.title("API密钥验证失败")
        dialog.geometry("550x450")
        dialog.transient(self.root)
        dialog.grab_set()
        
        self.dialogs.append(dialog)
        
        def on_dialog_close():
            if dialog in self.dialogs:
                self.dialogs.remove(dialog)
            dialog.destroy()
        
        dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
        
        main_frame = tk.Frame(dialog, bg='white')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        error_header = tk.Frame(main_frame, bg='#F56C6C', pady=10)
        error_header.pack(fill='x')
        tk.Label(error_header, text=f"❌ {error_type}", font=('微软雅黑', 14, 'bold'), 
                fg='white', bg='#F56C6C').pack()
        
        detail_frame = tk.LabelFrame(main_frame, text="错误详情", font=('微软雅黑', 10), bg='white', padx=10, pady=10)
        detail_frame.pack(fill='x', pady=15)
        
        tk.Label(detail_frame, text=error_detail, fg='#F56C6C', bg='white', 
                font=('微软雅黑', 10), justify='left', wraplength=480).pack(anchor='w')
        
        solution_frame = tk.LabelFrame(main_frame, text="解决方案", font=('微软雅黑', 10), bg='white', padx=10, pady=10)
        solution_frame.pack(fill='both', expand=True, pady=10)
        
        tk.Label(solution_frame, text=solution, fg='#409EFF', bg='white', 
                font=('微软雅黑', 9), justify='left', wraplength=480).pack(anchor='w')
        
        btn_frame = tk.Frame(main_frame, bg='white')
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="运行网络诊断", command=self.run_network_diagnosis,
                 bg='#E6A23C', fg='white', relief='flat', padx=15).pack(side='left', padx=5)
        
        tk.Button(btn_frame, text="查看帮助文档", command=self.show_api_help,
                 bg='#909399', fg='white', relief='flat', padx=15).pack(side='left', padx=5)
        
        tk.Button(btn_frame, text="关闭", command=on_dialog_close,
                 bg='#409EFF', fg='white', relief='flat', padx=20).pack(side='left', padx=20)
    
    def run_network_diagnosis(self):
        self.status_bar.config(text="正在诊断网络连接...")
        
        def diagnose_worker():
            diagnosis = self.ai_service.diagnose_connection_issues()
            
            self.root.after(0, lambda: self.status_bar.config(text="就绪"))
            
            result_text = "=" * 40 + "\n网络诊断报告\n" + "=" * 40 + "\n\n"
            
            if diagnosis['network_ok']:
                result_text += "✓ 网络连接: 正常\n"
            else:
                result_text += "✗ 网络连接: 异常\n"
            
            if diagnosis['api_reachable']:
                result_text += "✓ API服务器: 可达\n"
            else:
                result_text += "✗ API服务器: 不可达\n"
            
            if diagnosis['auth_works']:
                result_text += "✓ 认证功能: 正常\n"
            else:
                result_text += "✗ 认证功能: 异常\n"
            
            result_text += "\n" + "-" * 40 + "\n"
            
            if diagnosis['issues']:
                result_text += "发现的问题：\n"
                for issue in diagnosis['issues']:
                    result_text += f"  • {issue}\n"
                
                result_text += "\n建议解决方案：\n"
                for sol in diagnosis['solutions']:
                    result_text += f"  • {sol}\n"
            else:
                result_text += "未发现明显问题\n"
            
            self.root.after(0, lambda: self.show_diagnosis_result(result_text))
        
        thread = threading.Thread(target=diagnose_worker, daemon=True)
        thread.start()
    
    def show_diagnosis_result(self, result_text):
        dialog = tk.Toplevel(self.root)
        dialog.title("网络诊断结果")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        
        self.dialogs.append(dialog)
        
        def on_dialog_close():
            if dialog in self.dialogs:
                self.dialogs.remove(dialog)
            dialog.destroy()
        
        dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
        
        text_frame = tk.Frame(dialog)
        text_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        text_widget = tk.Text(text_frame, font=('Consolas', 10), wrap='word')
        text_widget.pack(fill='both', expand=True)
        text_widget.insert('1.0', result_text)
        text_widget.config(state='disabled')
        
        tk.Button(dialog, text="关闭", command=on_dialog_close,
                 bg='#409EFF', fg='white', relief='flat', padx=20).pack(pady=10)
    
    def show_api_help(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("API密钥获取帮助")
        dialog.geometry("600x550")
        dialog.transient(self.root)
        
        self.dialogs.append(dialog)
        
        def on_dialog_close():
            if dialog in self.dialogs:
                self.dialogs.remove(dialog)
            dialog.destroy()
        
        dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
        
        main_frame = tk.Frame(dialog, bg='white')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        title_label = tk.Label(main_frame, text="火山引擎方舟API密钥获取指南", 
                             font=('微软雅黑', 14, 'bold'), bg='white', fg='#409EFF')
        title_label.pack(pady=(0, 15))
        
        steps = [
            ("第一步：访问官网", "打开浏览器访问 https://www.volcengine.com/docs/82379"),
            ("第二步：注册/登录", "使用账号登录火山引擎（如没有账号需先注册）"),
            ("第三步：开通服务", "在方舟控制台开通豆包模型服务"),
            ("第四步：创建API Key", "在API Key管理页面创建新的API密钥"),
            ("第五步：复制密钥", "复制创建的API密钥，粘贴到本应用的输入框中")
        ]
        
        for step_title, step_desc in steps:
            step_frame = tk.Frame(main_frame, bg='white')
            step_frame.pack(fill='x', pady=5)
            
            tk.Label(step_frame, text=step_title, font=('微软雅黑', 10, 'bold'), 
                    bg='white', fg='#409EFF', width=15, anchor='w').pack(side='left')
            
            tk.Label(step_frame, text=step_desc, font=('微软雅黑', 9), 
                    bg='white', fg='#303133', anchor='w').pack(side='left', fill='x', expand=True)
        
        note_frame = tk.LabelFrame(main_frame, text="注意事项", font=('微软雅黑', 10), bg='white', padx=10, pady=10)
        note_frame.pack(fill='x', pady=15)
        
        notes = [
            "• API密钥请妥善保管，不要泄露给他人",
            "• 密钥通常以sk-开头",
            "• 确保账户有足够的余额或已开通免费额度",
            "• 如遇到权限问题，请检查是否已开通相应模型服务",
            "• 当前使用的模型: doubao-seed-2-0-lite-260215"
        ]
        
        for note in notes:
            tk.Label(note_frame, text=note, font=('微软雅黑', 9), bg='white', 
                    fg='#606266', anchor='w').pack(anchor='w', pady=2)
        
        tk.Button(main_frame, text="关闭", command=on_dialog_close,
                 bg='#409EFF', fg='white', relief='flat', padx=20).pack(pady=10)
    
    # ==================== 窗口事件 ====================
    def on_closing(self):
        if self.unsaved_changes:
            current_content = self.editor.get('1.0', 'end').strip()
            
            has_changes = False
            if hasattr(self, 'saved_content'):
                if current_content != self.saved_content:
                    has_changes = True
            else:
                if current_content.strip():
                    has_changes = True
            
            if has_changes:
                result = messagebox.askyesnocancel("确认退出", "您有未保存的内容，是否保存？")
                if result is True:
                    self.save_report(show_message=False)
                    self.force_close()
                elif result is False:
                    self.force_close()
            else:
                self.force_close()
        else:
            self.force_close()
    
    def force_close(self):
        self.is_closing = True
        
        for dialog in self.dialogs[:]:
            try:
                if dialog and dialog.winfo_exists():
                    dialog.destroy()
            except:
                pass
        
        self.dialogs.clear()
        
        try:
            for widget in self.root.winfo_children():
                try:
                    if isinstance(widget, tk.Toplevel):
                        widget.destroy()
                except:
                    pass
        except:
            pass
        
        try:
            if self.auto_save_timer:
                self.root.after_cancel(self.auto_save_timer)
                self.auto_save_timer = None
        except:
            pass
        
        try:
            self.root.quit()
            self.root.destroy()
        except:
            pass
        
        import sys
        sys.exit(0)
    
    def run(self):
        self.root.mainloop()


# ==================== 对话框类 ====================
class ContactDialog:
    def __init__(self, parent, title, name='', position=''):
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x200")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        main_frame = tk.Frame(self.dialog, padx=20, pady=20)
        main_frame.pack(fill='both', expand=True)
        
        tk.Label(main_frame, text="姓名:").grid(row=0, column=0, sticky='w', pady=10)
        
        self.name_entry = tk.Entry(main_frame, width=30)
        self.name_entry.grid(row=0, column=1, pady=10)
        self.name_entry.insert(0, name)
        
        tk.Label(main_frame, text="岗位:").grid(row=1, column=0, sticky='w', pady=10)
        
        self.position_entry = tk.Entry(main_frame, width=30)
        self.position_entry.grid(row=1, column=1, pady=10)
        self.position_entry.insert(0, position)
        
        btn_frame = tk.Frame(main_frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=20)
        
        tk.Button(btn_frame, text="确定", width=10, command=self.on_ok,
                 bg='#409EFF', fg='white', relief='flat').pack(side='left', padx=10)
        tk.Button(btn_frame, text="取消", width=10, command=self.on_cancel,
                 bg='#909399', fg='white', relief='flat').pack(side='left', padx=10)
        
        self.dialog.wait_window()
    
    def on_ok(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("警告", "请输入姓名！")
            return
        
        self.result = (name, self.position_entry.get().strip())
        self.dialog.destroy()
    
    def on_cancel(self):
        self.dialog.destroy()


class ContactDetailDialog:
    def __init__(self, parent, title, name, position, created_at='', updated_at=''):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("450x280")
        self.dialog.transient(parent)
        
        main_frame = tk.Frame(self.dialog, padx=25, pady=20)
        main_frame.pack(fill='both', expand=True)
        
        info_frame = tk.LabelFrame(main_frame, text="联系人信息", font=('微软雅黑', 11, 'bold'), padx=15, pady=15)
        info_frame.pack(fill='both', expand=True, pady=(0, 15))
        
        tk.Label(info_frame, text="姓 名：", font=('微软雅黑', 10), width=8, anchor='w').grid(row=0, column=0, pady=8, sticky='w')
        tk.Label(info_frame, text=name, font=('微软雅黑', 10), fg='#303133').grid(row=0, column=1, pady=8, sticky='w')
        
        tk.Label(info_frame, text="岗 位：", font=('微软雅黑', 10), width=8, anchor='w').grid(row=1, column=0, pady=8, sticky='w')
        tk.Label(info_frame, text=position or "未设置", font=('微软雅黑', 10), fg='#303133').grid(row=1, column=1, pady=8, sticky='w')
        
        time_frame = tk.Frame(info_frame)
        time_frame.grid(row=2, column=0, columnspan=2, pady=10, sticky='w')
        
        tk.Label(time_frame, text="创建时间：", font=('微软雅黑', 9), fg='#909399').pack(side='left')
        tk.Label(time_frame, text=created_at or "未知", font=('微软雅黑', 9), fg='#909399').pack(side='left', padx=(0, 20))
        
        tk.Label(time_frame, text="更新时间：", font=('微软雅黑', 9), fg='#909399').pack(side='left')
        tk.Label(time_frame, text=updated_at or "未知", font=('微软雅黑', 9), fg='#909399').pack(side='left')
        
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack()
        
        tk.Button(btn_frame, text="关闭", width=12, command=self.dialog.destroy,
                 bg='#909399', fg='white', relief='flat').pack()


class ReportDetailDialog:
    def __init__(self, parent, title, report):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("700x600")
        self.dialog.transient(parent)
        
        main_frame = tk.Frame(self.dialog, padx=25, pady=20)
        main_frame.pack(fill='both', expand=True)
        
        info_frame = tk.LabelFrame(main_frame, text="日报信息", font=('微软雅黑', 11, 'bold'), padx=15, pady=15)
        info_frame.pack(fill='x', pady=(0, 15))
        
        tk.Label(info_frame, text="日 期：", font=('微软雅黑', 10), width=8, anchor='w').grid(row=0, column=0, pady=5, sticky='w')
        tk.Label(info_frame, text=report[1], font=('微软雅黑', 10), fg='#303133').grid(row=0, column=1, pady=5, sticky='w')
        
        tk.Label(info_frame, text="汇报人：", font=('微软雅黑', 10), width=8, anchor='w').grid(row=1, column=0, pady=5, sticky='w')
        tk.Label(info_frame, text=report[2] or "未设置", font=('微软雅黑', 10), fg='#303133').grid(row=1, column=1, pady=5, sticky='w')
        
        tk.Label(info_frame, text="岗 位：", font=('微软雅黑', 10), width=8, anchor='w').grid(row=2, column=0, pady=5, sticky='w')
        tk.Label(info_frame, text=report[3] or "未设置", font=('微软雅黑', 10), fg='#303133').grid(row=2, column=1, pady=5, sticky='w')
        
        content_frame = tk.LabelFrame(main_frame, text="日报内容", font=('微软雅黑', 11, 'bold'), padx=15, pady=15)
        content_frame.pack(fill='both', expand=True, pady=(0, 15))
        
        content_text = scrolledtext.ScrolledText(content_frame, font=('微软雅黑', 10), wrap='word', height=15)
        content_text.pack(fill='both', expand=True)
        content_text.insert('1.0', report[4] or "无内容")
        content_text.config(state='disabled')
        
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack()
        
        tk.Button(btn_frame, text="关闭", width=12, command=self.dialog.destroy,
                 bg='#909399', fg='white', relief='flat').pack()


class AIResultDialog:
    def __init__(self, parent, original, optimized):
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("AI优化结果")
        self.dialog.geometry("900x700")
        self.dialog.transient(parent)
        
        main_frame = tk.Frame(self.dialog, padx=20, pady=20)
        main_frame.pack(fill='both', expand=True)
        
        title = tk.Label(main_frame, text="AI优化结果", font=('微软雅黑', 16, 'bold'))
        title.pack(anchor='w', pady=(0, 10))
        
        # 原文
        tk.Label(main_frame, text="===================== 原始内容 =====================", 
                font=('微软雅黑', 10), fg='#909399').pack(anchor='w')
        
        original_text = scrolledtext.ScrolledText(main_frame, height=8, font=('微软雅黑', 10))
        original_text.pack(fill='x', pady=(5, 15))
        original_text.insert('1.0', original)
        original_text.config(state='disabled')
        
        # 优化结果
        tk.Label(main_frame, text="===================== AI优化内容 =====================", 
                font=('微软雅黑', 10), fg='#67C23A').pack(anchor='w')
        
        self.optimized_text = scrolledtext.ScrolledText(main_frame, height=12, font=('微软雅黑', 10))
        self.optimized_text.pack(fill='both', expand=True, pady=(5, 15))
        self.optimized_text.insert('1.0', optimized)
        
        # 按钮
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack(fill='x', pady=(10, 0))
        
        tk.Label(btn_frame, text="提示: 绿色标题为AI优化后的内容", 
                font=('微软雅黑', 9), fg='#909399').pack(side='left')
        
        tk.Button(btn_frame, text="应用优化结果", command=self.on_replace,
                 bg='#67C23A', fg='white', relief='flat', padx=20).pack(side='right', padx=5)
        tk.Button(btn_frame, text="取消", command=self.on_cancel,
                 bg='#909399', fg='white', relief='flat', padx=20).pack(side='right', padx=5)
    
    def on_replace(self):
        self.result = self.optimized_text.get('1.0', 'end').strip()
        self.dialog.destroy()
    
    def on_cancel(self):
        self.dialog.destroy()


# ==================== 程序入口 ====================
if __name__ == '__main__':
    app = AIDailyApp()
    app.run()
