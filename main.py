import requests
from fake_useragent import UserAgent
from bs4 import BeautifulSoup
from dataclasses import dataclass, asdict
from pprint import pprint
import time
import json
from typing import List, Optional
from urllib.parse import urljoin


main_page = "https://habr.com/ru/articles/top/daily"
BASE_URL = "https://habr.com"


def get_url_html(url: str) -> str:
    """Получает HTML-контент страницы с рандомным User-Agent"""
    try:
        res = requests.get(url, headers={
            "User-Agent": UserAgent().google,
        }, timeout=10)
        res.raise_for_status()
        return res.text
    except requests.exceptions.RequestException as e:
        print(f"Ошибка при получении страницы {url}: {e}")
        return ""


def get_soup(html_text: str) -> BeautifulSoup:
    """Создает BeautifulSoup объект из HTML текста"""
    return BeautifulSoup(html_text, 'lxml')


@dataclass
class ArticleData:
    title: str
    views: str
    url: Optional[str] = None
    full_text: Optional[str] = None


def extract_article_links(soup: BeautifulSoup) -> List[str]:
    """Извлекает все ссылки на статьи со страницы"""
    links = []
    article_links = soup.find_all("a", class_="tm-title__link")

    for link in article_links:
        href = link.get('href')
        if href:
            full_url = urljoin(BASE_URL, href)
            links.append(full_url)

    return links


def get_article_full_text(article_url: str) -> str:
    """Получает полный текст статьи по URL"""
    html = get_url_html(article_url)
    if not html:
        return "Не удалось получить текст статьи"

    soup = get_soup(html)

    # Ищем основной контент статьи
    article_content = soup.find("div", class_="tm-article-body")
    if not article_content:
        return "Текст статьи не найден"

    # Извлекаем текст, убираем лишние пробелы и переносы
    text = article_content.get_text(separator='\n', strip=True)
    return text


def get_all_habr_posts(soup: BeautifulSoup) -> List[ArticleData]:
    """Получает данные всех статей со страницы, включая ссылки и полный текст"""
    posts_data = []

    # Сначала получаем все ссылки на статьи
    article_links = extract_article_links(soup)

    all_articles_soup = soup.find_all(
        "article", class_="tm-articles-list__item")

    for i, article_soup in enumerate(all_articles_soup):
        try:
            # Извлекаем заголовок
            title_element = article_soup.find("a", class_="tm-title__link")
            article_title = title_element.find(
                "span").text if title_element else "Нет заголовка"

            # Извлекаем количество просмотров
            views_element = article_soup.find(
                "span", class_="tm-icon-counter__value")
            article_views = views_element.text if views_element else "0"

            # Получаем ссылку на статью
            article_url = article_links[i] if i < len(article_links) else None

            # Получаем полный текст статьи (с задержкой чтобы не нагружать сервер)
            full_text = ""
            if article_url:
                print(f"Получаем текст статьи: {article_title}")
                time.sleep(1)  # Задержка между запросами
                full_text = get_article_full_text(article_url)

            posts_data.append(ArticleData(
                title=article_title,
                views=article_views,
                url=article_url,
                full_text=full_text
            ))

        except Exception as e:
            print(f"Ошибка при обработке статьи {i}: {e}")
            continue

    return posts_data


def save_articles_to_json(articles: List[ArticleData], filename: str = "habr_articles.json"):
    """Сохраняет статьи в JSON файл"""
    # Преобразуем датаклассы в словари
    articles_dict = [asdict(article) for article in articles]

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(articles_dict, f, ensure_ascii=False, indent=2, default=str)

    print(f"Сохранено {len(articles)} статей в файл {filename}")


def main():
    """Основная функция"""
    print("Начинаем сбор статей с Habr...")

    # Получаем главную страницу
    html = get_url_html(main_page)
    if not html:
        print("Не удалось получить главную страницу")
        return

    soup = get_soup(html)

    # Получаем все статьи с полным текстом
    posts = get_all_habr_posts(soup)

    # Выводим результаты
    print(f"\nНайдено статей: {len(posts)}")
    print("\nПервые 3 статьи:")
    for i, post in enumerate(posts[:3]):
        print(f"{i+1}. {post.title}")
        print(f"   Просмотры: {post.views}")
        print(f"   Ссылка: {post.url}")
        print(
            f"   Текст (первые 200 символов): {post.full_text[:200]}..." if post.full_text else "   Текст: не получен")
        print()

    # Сохраняем в файл
    save_articles_to_json(posts)
    print("Готово!")


if __name__ == "__main__":
    main()
