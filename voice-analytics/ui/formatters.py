import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

def local_date(value):
    dt=datetime.fromisoformat(value.replace('Z','+00:00'))
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(ZoneInfo(os.getenv('LEIA_TIMEZONE','America/Maceio')))

def date_label(value): return local_date(value).strftime('%d/%m/%Y às %H:%M')
def number(value, digits=1): return f'{value:.{digits}f}'.replace('.',',')
