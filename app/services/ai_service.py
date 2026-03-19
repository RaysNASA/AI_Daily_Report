import requests
import json
import logging

logger = logging.getLogger(__name__)

class AIService:
    """AI服务类 - 集成豆包AI API"""
    
    def __init__(self):
        self.api_url = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
        self.api_key = ""
        self.model = "doubao-lite-4k"
        self.timeout = 30
    
    def set_api_key(self, api_key: str):
        """设置API密钥"""
        self.api_key = api_key
    
    def optimize_text(self, content: str) -> tuple:
        """
        使用AI优化文本内容
        返回: (success: bool, result: str, error: str)
        """
        if not self.api_key:
            return False, "", "请先配置API密钥"
        
        if not content or content.strip() == "":
            return False, "", "内容不能为空"
        
        system_prompt = """你是一个工作日报优化助手。请对用户的工作日报内容进行优化：
1. 优化语言表达，使内容更加清晰、专业
2. 梳理逻辑结构，使汇报更有条理
3. 适当补充完善，使内容更加丰富
4. 保持原文的核心意思不变

请直接输出优化后的内容，不要添加任何解释或前缀。"""
        
        user_prompt = f"请优化以下工作日报内容：\n\n{content}"
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 4096
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'choices' in result and len(result['choices']) > 0:
                    optimized_text = result['choices'][0]['message']['content']
                    return True, optimized_text, ""
                else:
                    return False, "", "AI返回结果格式错误"
            elif response.status_code == 401:
                return False, "", "API密钥无效，请检查配置"
            elif response.status_code == 429:
                return False, "", "请求过于频繁，请稍后再试"
            else:
                error_msg = f"API请求失败: {response.status_code}"
                try:
                    error_data = response.json()
                    if 'error' in error_data:
                        error_msg = error_data['error'].get('message', error_msg)
                except:
                    pass
                return False, "", error_msg
                
        except requests.exceptions.Timeout:
            return False, "", "请求超时，请检查网络连接"
        except requests.exceptions.ConnectionError:
            return False, "", "网络连接失败，请检查网络"
        except Exception as e:
            logger.error(f"AI优化异常: {str(e)}")
            return False, "", f"发生错误: {str(e)}"
    
    def is_configured(self) -> bool:
        """检查是否已配置API密钥"""
        return bool(self.api_key)

ai_service = AIService()
