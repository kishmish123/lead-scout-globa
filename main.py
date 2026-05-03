import requests
import urllib3
import ssl
import pandas as pd
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

# Полный игнор SSL для корректной работы на Mac
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
ssl._create_default_https_context = ssl._create_unverified_context

console = Console()

def get_coordinates(city_name):
    """Поиск координат города через Nominatim"""
    url = f"https://nominatim.openstreetmap.org/search?q={city_name}&format=json&limit=1"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, verify=False, timeout=15)
        data = response.json()
        return (float(data[0]['lat']), float(data[0]['lon'])) if data else None
    except: return None

def find_all_leads(lat, lon, key, value, radius=3000):
    """Глубокий поиск заведений без сайта (Stealth Mode)"""
    url = "https://overpass-api.de/api/interpreter"
    
    query = f"""
    [out:json][timeout:90];
    (
      node["{key}"="{value}"](around:{radius},{lat},{lon});
      way["{key}"="{value}"](around:{radius},{lat},{lon});
    );
    out center tags;
    """
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
        'Referer': 'https://www.openstreetmap.org/'
    }
    
    try:
        response = requests.post(url, data={'data': query}, headers=headers, verify=False, timeout=100)
        if response.status_code != 200:
            return []

        data = response.json()
        leads = []
        for el in data.get('elements', []):
            tags = el.get('tags', {})
            if 'name' in tags and 'website' not in tags:
                e_lat = el.get('lat') or el.get('center', {}).get('lat')
                e_lon = el.get('lon') or el.get('center', {}).get('lon')
                
                leads.append({
                    "Название": tags.get("name"),
                    "Телефон": tags.get("phone", "Не указан"),
                    "Адрес": tags.get("addr:street", "Не указан"),
                    "Google Maps": f"https://www.google.com/maps/search/?api=1&query={e_lat},{e_lon}"
                })
        return leads
    except: return []

def save_to_excel(leads, city, b_type):
    """Сохранение результатов в файл Excel"""
    if not leads: return None
    df = pd.DataFrame(leads)
    df['Город'] = city.capitalize()
    df['Категория'] = b_type
    df['Вердикт'] = "Нужна разработка сайта"
    df['Дата парсинга'] = datetime.now().strftime("%d.%m.%Y")
    
    # Красивый порядок колонок
    cols = ['Город', 'Категория', 'Название', 'Телефон', 'Адрес', 'Google Maps', 'Вердикт', 'Дата парсинга']
    df = df[cols]
    
    filename = f"leads_{city.lower()}_{b_type}.xlsx"
    df.to_excel(filename, index=False)
    return filename

def main():
    console.print(Panel.fit("🏆 B2B PROSPECTOR: GLOBAL EDITION v2.4", style="bold gold1"))
    
    # Тот самый исправленный ввод города
    city = console.input("[yellow]📍 Введите город (например, Dubai или Moscow): [/yellow]")
    
    console.print("\n[blue]Выберите категорию бизнеса:[/blue]")
    console.print("1. Рестораны\n2. Кафе\n3. Отели\n4. Автосервисы")
    choice = console.input("[yellow]Ваш выбор (номер): [/yellow]")
    
    cats = {
        "1": ("amenity", "restaurant"),
        "2": ("amenity", "cafe"),
        "3": ("tourism", "hotel"),
        "4": ("shop", "car_repair")
    }
    key, value = cats.get(choice, ("amenity", "restaurant"))

    coords = get_coordinates(city)
    if not coords:
        console.print(f"[red]❌ Не удалось найти город '{city}'. Проверьте написание.[/red]")
        return

    # Радиус 3км - оптимально для любого города
    radius = 3000
    console.print(f"[cyan]🔎 Глубокий поиск {value} в {city.capitalize()}...[/cyan]")
    
    leads = find_all_leads(coords[0], coords[1], key, value, radius)

    if leads:
        fname = save_to_excel(leads, city, value)
        
        table = Table(title=f"Лиды: {value.upper()} ({city.capitalize()})")
        table.add_column("Название", style="white")
        table.add_column("Статус", style="green")
        for l in leads[:10]:
            table.add_row(l['Название'], "✅ Найдено")
            
        console.print(table)
        console.print(f"\n[bold green]🔥 УСПЕХ! Найдено лидов: {len(leads)}[/bold green]")
        console.print(f"📄 Файл [bold white]{fname}[/bold white] готов для работы.")
    else:
        console.print("[yellow]Ничего не найдено. Попробуйте сменить категорию.[/yellow]")

if __name__ == "__main__":
    main()