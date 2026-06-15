from datetime import datetime

def parse_timestamp(timestamp_str: str) -> datetime:
    timestamp_str = str(timestamp_str).strip()
    
    try:
        return datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
    except ValueError:
        pass
    try:
        return datetime.strptime(timestamp_str, "%Y-%m-%d %I:%M:%S %p")
    except ValueError:
        pass
    try:
        return datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        pass
    
    raise ValueError(f"파싱 불가능한 timestamp 형식: {timestamp_str}")