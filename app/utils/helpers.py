from datetime import datetime

def format_date_chinese(date: datetime = None) -> str:
    """格式化日期为中文格式: xxxx年xx月xx日"""
    if date is None:
        date = datetime.now()
    return f"{date.year}年{date.month:02d}月{date.day:02d}日"

def parse_chinese_date(date_str: str) -> datetime:
    """解析中文日期字符串为datetime对象"""
    try:
        date_str = date_str.replace('年', '-').replace('月', '-').replace('日', '')
        return datetime.strptime(date_str, '%Y-%m-%d')
    except:
        return datetime.now()

def get_today_chinese() -> str:
    """获取今天的中文日期格式"""
    return format_date_chinese()

def format_datetime(dt: datetime = None) -> str:
    """格式化日期时间"""
    if dt is None:
        dt = datetime.now()
    return dt.strftime('%Y-%m-%d %H:%M:%S')

def truncate_text(text: str, max_length: int = 50) -> str:
    """截断文本"""
    if len(text) <= max_length:
        return text
    return text[:max_length] + '...'
