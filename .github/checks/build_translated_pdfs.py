#!/usr/bin/env python3
"""Build all 11 translated web and PDF editions from translations/editions/<lang>.tar.xz.

For each target language:
  1. Safely unpacks `translations/editions/<lang>.tar.xz` into a temporary source dir.
  2. Builds the live translated mdBook HTML site directly into `<out-dir>/<lang>/`
     using `MDBOOK_BOOK__SRC`, `MDBOOK_BOOK__LANGUAGE`, `MDBOOK_BOOK__TITLE`, and
     (for Arabic) `MDBOOK_BOOK__TEXT_DIRECTION=rtl`, restoring stable `mathjax.js`,
     `spectrum.js`, and `theme/` CSS filenames inside `<out-dir>/<lang>/`.
  3. Unless `--web-only` is set, builds `<out-dir>/stochology-<lang>.pdf` via
     `build_pdf.py <out-dir>/<lang> <out-dir>/stochology-<lang>.pdf` with `--lang`,
     `--src-dir`, and `--chrome-json`.
  4. Removes temporary unpacked source directories in `finally:`.

Usage:
    python3 .github/checks/build_translated_pdfs.py [--langs pt-BR,ar] [--out-dir book] [--jobs 1] [--web-only]
"""

from __future__ import annotations

import argparse
import concurrent.futures
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from dataclasses import dataclass

import tomllib

_CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(_CHECKS_DIR))
BUILD_PDF_SCRIPT = os.path.join(ROOT, ".github", "checks", "build_pdf.py")
EDITIONS_DIR = os.path.join(ROOT, "translations", "editions")
CHROME_DIR = os.path.join(ROOT, "translations", "chrome")

with open(os.path.join(_CHECKS_DIR, "publishing.toml"), "rb") as _pub_f:
    _PUB = tomllib.load(_pub_f)

ALL_LANGS: tuple[str, ...] = tuple(_PUB["languages"]["all"])

GITHUB_PAGES_SAFE_MIB = float(_PUB["site"]["github_pages_safe_mib"])


@dataclass
class BuildResult:
    lang: str
    web_dir: str
    web_bytes: int
    pages: int
    pdf_bytes: int
    elapsed_s: float
    output_pdf: str | None


def _safe_extract_tar_xz(archive_path: str, dest_dir: str) -> int:
    """Safely extract a .tar.xz archive into dest_dir, rejecting path traversal or links."""
    abs_dest = os.path.abspath(dest_dir)
    extracted = 0
    with tarfile.open(archive_path, "r:xz") as tf:
        for member in tf.getmembers():
            if member.issym() or member.islnk() or member.isdev() or member.isfifo() or member.ischr() or member.isblk():
                raise ValueError(f"Unsafe tar member type in {archive_path}: {member.name!r}")
            raw_name = member.name.lstrip("./")
            if not raw_name:
                continue
            if os.path.isabs(member.name) or ".." in os.path.normpath(member.name).split(os.sep):
                raise ValueError(f"Unsafe tar member path in {archive_path}: {member.name!r}")
            target = os.path.abspath(os.path.join(abs_dest, member.name))
            if target != abs_dest and not target.startswith(abs_dest + os.sep):
                raise ValueError(f"Tar path traversal blocked in {archive_path}: {member.name!r}")
            if member.isdir():
                os.makedirs(target, exist_ok=True)
            elif member.isfile():
                os.makedirs(os.path.dirname(target), exist_ok=True)
                src_f = tf.extractfile(member)
                if src_f is None:
                    raise ValueError(f"Could not read tar member {member.name!r} from {archive_path}")
                with src_f, open(target, "wb") as out_f:
                    shutil.copyfileobj(src_f, out_f)
                extracted += 1
    return extracted


def _dir_size_bytes(path: str) -> int:
    total = 0
    for dirpath, _, filenames in os.walk(path):
        for fname in filenames:
            fpath = os.path.join(dirpath, fname)
            if os.path.isfile(fpath):
                total += os.path.getsize(fpath)
    return total


_MDBOOK_UI_I18N: dict[str, dict[str, str]] = {
    "pt-BR": {
        "search": "Pesquisar neste livro...",
        "search_tip": "Pesquisar (`/`)",
        "toggle_search": "Alternar barra de pesquisa",
        "toc": "Sumário",
        "toggle_toc": "Alternar sumário",
        "prev": "Capítulo anterior",
        "next": "Próximo capítulo",
        "git_repo": "Repositório Git",
        "page_nav": "Navegação da página",
        "appearance": "Aparência e espectro de luz",
    },
    "es": {
        "search": "Buscar en este libro...",
        "search_tip": "Buscar (`/`)",
        "toggle_search": "Alternar barra de búsqueda",
        "toc": "Tabla de contenido",
        "toggle_toc": "Alternar tabla de contenido",
        "prev": "Capítulo anterior",
        "next": "Capítulo siguiente",
        "git_repo": "Repositorio Git",
        "page_nav": "Navegación de página",
        "appearance": "Apariencia y espectro de luz",
    },
    "zh-CN": {
        "search": "搜索本书...",
        "search_tip": "搜索（`/`）",
        "toggle_search": "切换搜索栏",
        "toc": "目录",
        "toggle_toc": "切换目录",
        "prev": "上一章",
        "next": "下一章",
        "git_repo": "Git 仓库",
        "page_nav": "页面导航",
        "appearance": "外观与光谱",
    },
    "hi": {
        "search": "इस पुस्तक में खोजें...",
        "search_tip": "खोजें (`/`)",
        "toggle_search": "खोज पट्टी टॉगल करें",
        "toc": "विषय-सूची",
        "toggle_toc": "विषय-सूची टॉगल करें",
        "prev": "पिछला अध्याय",
        "next": "अगला अध्याय",
        "git_repo": "Git रिपॉज़िटरी",
        "page_nav": "पृष्ठ नेविगेशन",
        "appearance": "रूप-रंग और प्रकाश स्पेक्ट्रम",
    },
    "ru": {
        "search": "Поиск по книге...",
        "search_tip": "Поиск (`/`)",
        "toggle_search": "Показать/скрыть строку поиска",
        "toc": "Содержание",
        "toggle_toc": "Показать/скрыть содержание",
        "prev": "Предыдущая глава",
        "next": "Следующая глава",
        "git_repo": "Репозиторий Git",
        "page_nav": "Навигация по страницам",
        "appearance": "Оформление и спектр света",
    },
    "ar": {
        "search": "ابحث في هذا الكتاب...",
        "search_tip": "بحث (`/`)",
        "toggle_search": "إظهار/إخفاء شريط البحث",
        "toc": "جدول المحتويات",
        "toggle_toc": "إظهار/إخفاء جدول المحتويات",
        "prev": "الفصل السابق",
        "next": "الفصل التالي",
        "git_repo": "مستودع Git",
        "page_nav": "التنقل بين الصفحات",
        "appearance": "المظهر وطيف الضوء",
    },
    "af": {
        "search": "Deursoek hierdie boek...",
        "search_tip": "Soek (`/`)",
        "toggle_search": "Wissel soekbalk",
        "toc": "Inhoudsopgawe",
        "toggle_toc": "Wissel inhoudsopgawe",
        "prev": "Vorige hoofstuk",
        "next": "Volgende hoofstuk",
        "git_repo": "Git-bewaarplek",
        "page_nav": "Bladsynavigasie",
        "appearance": "Voorkoms en ligspektrum",
    },
    "fr": {
        "search": "Rechercher dans ce livre...",
        "search_tip": "Rechercher (`/`)",
        "toggle_search": "Afficher/masquer la barre de recherche",
        "toc": "Table des matières",
        "toggle_toc": "Afficher/masquer la table des matières",
        "prev": "Chapitre précédent",
        "next": "Chapitre suivant",
        "git_repo": "Dépôt Git",
        "page_nav": "Navigation de page",
        "appearance": "Apparence et spectre lumineux",
    },
    "it": {
        "search": "Cerca in questo libro...",
        "search_tip": "Cerca (`/`)",
        "toggle_search": "Mostra/nascondi barra di ricerca",
        "toc": "Indice",
        "toggle_toc": "Mostra/nascondi indice",
        "prev": "Capitolo precedente",
        "next": "Capitolo successivo",
        "git_repo": "Repository Git",
        "page_nav": "Navigazione pagina",
        "appearance": "Aspetto e spettro luminoso",
    },
    "de": {
        "search": "In diesem Buch suchen...",
        "search_tip": "Suchen (`/`)",
        "toggle_search": "Suchleiste umschalten",
        "toc": "Inhaltsverzeichnis",
        "toggle_toc": "Inhaltsverzeichnis umschalten",
        "prev": "Vorheriges Kapitel",
        "next": "Nächstes Kapitel",
        "git_repo": "Git-Repository",
        "page_nav": "Seitennavigation",
        "appearance": "Erscheinungsbild und Lichtspektrum",
    },
    "ja": {
        "search": "本書を検索...",
        "search_tip": "検索（`/`）",
        "toggle_search": "検索バーを切り替え",
        "toc": "目次",
        "toggle_toc": "目次を切り替え",
        "prev": "前の章",
        "next": "次の章",
        "git_repo": "Git リポジトリ",
        "page_nav": "ページナビゲーション",
        "appearance": "外観と光スペクトル",
    },
}


_MDBOOK_UI_EXTRA: dict[str, dict[str, str]] = {
    "pt-BR": {
        "loading": "Carregando {title}...",
        "help_title": "Atalhos de teclado",
        "help_nav": "Pressione <kbd>←</kbd> ou <kbd>→</kbd> para navegar entre capítulos",
        "help_search": "Pressione <kbd>S</kbd> ou <kbd>/</kbd> para pesquisar no livro",
        "help_show": "Pressione <kbd>?</kbd> para mostrar esta ajuda",
        "help_hide": "Pressione <kbd>Esc</kbd> para ocultar esta ajuda",
        "mode_label": "Aparência", "auto": "Auto", "light": "Claro", "dark": "Escuro",
        "spectrum_label": "Espectro da luz", "bands_aria": "Faixas espectrais",
        "min_lbl": "360 nm · UV", "max_lbl": "700 nm · Vermelho", "reset": "Restaurar padrão",
        "red": "Vermelho", "orange": "Laranja", "yellow": "Amarelo", "green": "Verde",
        "blue": "Azul", "indigo": "Anil", "violet": "Violeta",
        "search_one": " resultado de busca para ", "search_many": " resultados de busca para ",
        "search_none": "Nenhum resultado de busca para ", "search_teaser_aria": "Trecho do resultado da busca",
        "copy_code": "Copiar para a área de transferência", "copied_code": "Copiado!",
        "copy_err": "Erro na área de transferência!", "run_code": "Executar este código",
        "undo_code": "Desfazer alterações", "show_hidden": "Mostrar linhas ocultas", "hide_lines": "Ocultar linhas",
        "sc_prologue": "Prólogo", "sc_book1": "Livro I", "sc_ch06": "Cap. 06", "sc_glossary": "Glossário",
    },
    "es": {
        "loading": "Cargando {title}...",
        "help_title": "Atajos de teclado",
        "help_nav": "Pulsa <kbd>←</kbd> o <kbd>→</kbd> para navegar entre capítulos",
        "help_search": "Pulsa <kbd>S</kbd> o <kbd>/</kbd> para buscar en el libro",
        "help_show": "Pulsa <kbd>?</kbd> para mostrar esta ayuda",
        "help_hide": "Pulsa <kbd>Esc</kbd> para ocultar esta ayuda",
        "mode_label": "Apariencia", "auto": "Auto", "light": "Claro", "dark": "Oscuro",
        "spectrum_label": "Espectro de la luz", "bands_aria": "Bandas espectrales",
        "min_lbl": "360 nm · UV", "max_lbl": "700 nm · Rojo", "reset": "Restaurar",
        "red": "Rojo", "orange": "Naranja", "yellow": "Amarillo", "green": "Verde",
        "blue": "Azul", "indigo": "Índigo", "violet": "Violeta",
        "search_one": " resultado de búsqueda para ", "search_many": " resultados de búsqueda para ",
        "search_none": "Sin resultados de búsqueda para ", "search_teaser_aria": "Extracto del resultado de búsqueda",
        "copy_code": "Copiar al portapapeles", "copied_code": "¡Copiado!",
        "copy_err": "¡Error del portapapeles!", "run_code": "Ejecutar este código",
        "undo_code": "Deshacer cambios", "show_hidden": "Mostrar líneas ocultas", "hide_lines": "Ocultar líneas",
        "sc_prologue": "Prólogo", "sc_book1": "Libro I", "sc_ch06": "Cap. 06", "sc_glossary": "Glosario",
    },
    "zh-CN": {
        "loading": "正在加载 {title}...",
        "help_title": "键盘快捷键",
        "help_nav": "按 <kbd>←</kbd> 或 <kbd>→</kbd> 切换章节",
        "help_search": "按 <kbd>S</kbd> 或 <kbd>/</kbd> 在本书中搜索",
        "help_show": "按 <kbd>?</kbd> 显示此帮助",
        "help_hide": "按 <kbd>Esc</kbd> 隐藏此帮助",
        "mode_label": "外观模式", "auto": "自动", "light": "浅色", "dark": "深色",
        "spectrum_label": "光谱色", "bands_aria": "光谱波段",
        "min_lbl": "360 nm · 紫外", "max_lbl": "700 nm · 红", "reset": "恢复默认",
        "red": "红", "orange": "橙", "yellow": "黄", "green": "绿",
        "blue": "蓝", "indigo": "靛", "violet": "紫",
        "search_one": " 条搜索结果：", "search_many": " 条搜索结果：",
        "search_none": "未找到搜索结果：", "search_teaser_aria": "搜索结果摘要",
        "copy_code": "复制到剪贴板", "copied_code": "已复制！",
        "copy_err": "剪贴板错误！", "run_code": "运行此代码",
        "undo_code": "撤销更改", "show_hidden": "显示隐藏行", "hide_lines": "隐藏行",
        "sc_prologue": "序言", "sc_book1": "卷一", "sc_ch06": "第06章", "sc_glossary": "术语表",
    },
    "hi": {
        "loading": "{title} लोड हो रहा है...",
        "help_title": "कीबोर्ड शॉर्टकट",
        "help_nav": "अध्यायों के बीच जाने के लिए <kbd>←</kbd> या <kbd>→</kbd> दबाएँ",
        "help_search": "पुस्तक में खोजने के लिए <kbd>S</kbd> या <kbd>/</kbd> दबाएँ",
        "help_show": "यह सहायता दिखाने के लिए <kbd>?</kbd> दबाएँ",
        "help_hide": "यह सहायता छिपाने के लिए <kbd>Esc</kbd> दबाएँ",
        "mode_label": "रूप", "auto": "स्वतः", "light": "हल्का", "dark": "गहरा",
        "spectrum_label": "प्रकाश स्पेक्ट्रम", "bands_aria": "स्पेक्ट्रल बैंड",
        "min_lbl": "360 nm · UV", "max_lbl": "700 nm · लाल", "reset": "डिफ़ॉल्ट रीसेट",
        "red": "लाल", "orange": "नारंगी", "yellow": "पीला", "green": "हरा",
        "blue": "नीला", "indigo": "जामुनी", "violet": "बैंगनी",
        "search_one": " खोज परिणाम: ", "search_many": " खोज परिणाम: ",
        "search_none": "कोई खोज परिणाम नहीं: ", "search_teaser_aria": "खोज परिणाम झलक",
        "copy_code": "क्लिपबोर्ड पर कॉपी करें", "copied_code": "कॉपी हो गया!",
        "copy_err": "क्लिपबोर्ड त्रुटि!", "run_code": "यह कोड चलाएँ",
        "undo_code": "परिवर्तन पूर्ववत करें", "show_hidden": "छिपी पंक्तियाँ दिखाएँ", "hide_lines": "पंक्तियाँ छिपाएँ",
        "sc_prologue": "प्रस्तावना", "sc_book1": "ग्रंथ I", "sc_ch06": "अ. 06", "sc_glossary": "शब्दावली",
    },
    "ru": {
        "loading": "Загрузка {title}...",
        "help_title": "Сочетания клавиш",
        "help_nav": "Нажмите <kbd>←</kbd> или <kbd>→</kbd> для перехода между главами",
        "help_search": "Нажмите <kbd>S</kbd> или <kbd>/</kbd> для поиска по книге",
        "help_show": "Нажмите <kbd>?</kbd>, чтобы показать справку",
        "help_hide": "Нажмите <kbd>Esc</kbd>, чтобы скрыть справку",
        "mode_label": "Оформление", "auto": "Авто", "light": "Светлая", "dark": "Тёмная",
        "spectrum_label": "Спектр света", "bands_aria": "Спектральные полосы",
        "min_lbl": "360 нм · УФ", "max_lbl": "700 нм · Красный", "reset": "Сбросить",
        "red": "Красный", "orange": "Оранжевый", "yellow": "Жёлтый", "green": "Зелёный",
        "blue": "Синий", "indigo": "Индиго", "violet": "Фиолетовый",
        "search_one": " результат поиска для ", "search_many": " результатов поиска для ",
        "search_none": "Нет результатов поиска для ", "search_teaser_aria": "Фрагмент результата поиска",
        "copy_code": "Копировать в буфер обмена", "copied_code": "Скопировано!",
        "copy_err": "Ошибка буфера обмена!", "run_code": "Запустить этот код",
        "undo_code": "Отменить изменения", "show_hidden": "Показать скрытые строки", "hide_lines": "Скрыть строки",
        "sc_prologue": "Пролог", "sc_book1": "Книга I", "sc_ch06": "Гл. 06", "sc_glossary": "Глоссарий",
    },
    "ar": {
        "loading": "جارٍ تحميل {title}...",
        "help_title": "اختصارات لوحة المفاتيح",
        "help_nav": "اضغط <kbd>←</kbd> أو <kbd>→</kbd> للتنقل بين الفصول",
        "help_search": "اضغط <kbd>S</kbd> أو <kbd>/</kbd> للبحث في الكتاب",
        "help_show": "اضغط <kbd>?</kbd> لإظهار هذه المساعدة",
        "help_hide": "اضغط <kbd>Esc</kbd> لإخفاء هذه المساعدة",
        "mode_label": "المظهر", "auto": "تلقائي", "light": "فاتح", "dark": "داكن",
        "spectrum_label": "طيف الضوء", "bands_aria": "نطاقات الطيف",
        "min_lbl": "360 نانومتر · UV", "max_lbl": "700 نانومتر · أحمر", "reset": "إعادة الضبط",
        "red": "أحمر", "orange": "برتقالي", "yellow": "أصفر", "green": "أخضر",
        "blue": "أزرق", "indigo": "نيلي", "violet": "بنفسجي",
        "search_one": " نتيجة بحث عن ", "search_many": " نتائج بحث عن ",
        "search_none": "لا توجد نتائج بحث عن ", "search_teaser_aria": "مقتطف نتيجة البحث",
        "copy_code": "نسخ إلى الحافظة", "copied_code": "تم النسخ!",
        "copy_err": "خطأ في الحافظة!", "run_code": "تشغيل هذا الكود",
        "undo_code": "التراجع عن التغييرات", "show_hidden": "إظهار الأسطر المخفية", "hide_lines": "إخفاء الأسطر",
        "sc_prologue": "الاستهلال", "sc_book1": "الكتاب I", "sc_ch06": "فصل 06", "sc_glossary": "المسرد",
    },
    "af": {
        "loading": "Laai {title}...",
        "help_title": "Sleutelbordkortpaaie",
        "help_nav": "Druk <kbd>←</kbd> of <kbd>→</kbd> om tussen hoofstukke te navigeer",
        "help_search": "Druk <kbd>S</kbd> of <kbd>/</kbd> om in die boek te soek",
        "help_show": "Druk <kbd>?</kbd> om hierdie hulp te wys",
        "help_hide": "Druk <kbd>Esc</kbd> om hierdie hulp te versteek",
        "mode_label": "Voorkoms", "auto": "Outo", "light": "Lig", "dark": "Donker",
        "spectrum_label": "Ligspektrum", "bands_aria": "Spektrale bande",
        "min_lbl": "360 nm · UV", "max_lbl": "700 nm · Rooi", "reset": "Herstel verstek",
        "red": "Rooi", "orange": "Oranje", "yellow": "Geel", "green": "Groen",
        "blue": "Blou", "indigo": "Indigo", "violet": "Violet",
        "search_one": " soekresultaat vir ", "search_many": " soekresultate vir ",
        "search_none": "Geen soekresultate vir ", "search_teaser_aria": "Soekresultaat-voorskou",
        "copy_code": "Kopieer na knipbord", "copied_code": "Gekopieer!",
        "copy_err": "Knipbordfout!", "run_code": "Voer hierdie kode uit",
        "undo_code": "Ontdoen veranderinge", "show_hidden": "Wys versteekte reëls", "hide_lines": "Versteek reëls",
        "sc_prologue": "Proloog", "sc_book1": "Boek I", "sc_ch06": "Hf. 06", "sc_glossary": "Woordelys",
    },
    "fr": {
        "loading": "Chargement de {title}...",
        "help_title": "Raccourcis clavier",
        "help_nav": "Appuyez sur <kbd>←</kbd> ou <kbd>→</kbd> pour naviguer entre les chapitres",
        "help_search": "Appuyez sur <kbd>S</kbd> ou <kbd>/</kbd> pour rechercher dans le livre",
        "help_show": "Appuyez sur <kbd>?</kbd> pour afficher cette aide",
        "help_hide": "Appuyez sur <kbd>Esc</kbd> pour masquer cette aide",
        "mode_label": "Apparence", "auto": "Auto", "light": "Clair", "dark": "Sombre",
        "spectrum_label": "Spectre lumineux", "bands_aria": "Bandes spectrales",
        "min_lbl": "360 nm · UV", "max_lbl": "700 nm · Rouge", "reset": "Réinitialiser",
        "red": "Rouge", "orange": "Orange", "yellow": "Jaune", "green": "Vert",
        "blue": "Bleu", "indigo": "Indigo", "violet": "Violet",
        "search_one": " résultat pour ", "search_many": " résultats pour ",
        "search_none": "Aucun résultat pour ", "search_teaser_aria": "Extrait du résultat de recherche",
        "copy_code": "Copier dans le presse-papiers", "copied_code": "Copié !",
        "copy_err": "Erreur du presse-papiers !", "run_code": "Exécuter ce code",
        "undo_code": "Annuler les modifications", "show_hidden": "Afficher les lignes masquées", "hide_lines": "Masquer les lignes",
        "sc_prologue": "Prologue", "sc_book1": "Livre I", "sc_ch06": "Ch. 06", "sc_glossary": "Glossaire",
    },
    "it": {
        "loading": "Caricamento di {title}...",
        "help_title": "Scorciatoie da tastiera",
        "help_nav": "Premi <kbd>←</kbd> o <kbd>→</kbd> per navigare tra i capitoli",
        "help_search": "Premi <kbd>S</kbd> o <kbd>/</kbd> per cercare nel libro",
        "help_show": "Premi <kbd>?</kbd> per mostrare questa guida",
        "help_hide": "Premi <kbd>Esc</kbd> per nascondere questa guida",
        "mode_label": "Aspetto", "auto": "Auto", "light": "Chiaro", "dark": "Scuro",
        "spectrum_label": "Spettro luminoso", "bands_aria": "Bande spettrali",
        "min_lbl": "360 nm · UV", "max_lbl": "700 nm · Rosso", "reset": "Ripristina",
        "red": "Rosso", "orange": "Arancione", "yellow": "Giallo", "green": "Verde",
        "blue": "Blu", "indigo": "Indaco", "violet": "Viola",
        "search_one": " risultato per ", "search_many": " risultati per ",
        "search_none": "Nessun risultato per ", "search_teaser_aria": "Anteprima del risultato di ricerca",
        "copy_code": "Copia negli appunti", "copied_code": "Copiato!",
        "copy_err": "Errore degli appunti!", "run_code": "Esegui questo codice",
        "undo_code": "Annulla modifiche", "show_hidden": "Mostra righe nascoste", "hide_lines": "Nascondi righe",
        "sc_prologue": "Prologo", "sc_book1": "Libro I", "sc_ch06": "Cap. 06", "sc_glossary": "Glossario",
    },
    "de": {
        "loading": "{title} wird geladen...",
        "help_title": "Tastaturkürzel",
        "help_nav": "Drücken Sie <kbd>←</kbd> oder <kbd>→</kbd>, um zwischen Kapiteln zu wechseln",
        "help_search": "Drücken Sie <kbd>S</kbd> oder <kbd>/</kbd>, um im Buch zu suchen",
        "help_show": "Drücken Sie <kbd>?</kbd>, um diese Hilfe anzuzeigen",
        "help_hide": "Drücken Sie <kbd>Esc</kbd>, um diese Hilfe auszublenden",
        "mode_label": "Darstellung", "auto": "Auto", "light": "Hell", "dark": "Dunkel",
        "spectrum_label": "Lichtspektrum", "bands_aria": "Spektralbänder",
        "min_lbl": "360 nm · UV", "max_lbl": "700 nm · Rot", "reset": "Zurücksetzen",
        "red": "Rot", "orange": "Orange", "yellow": "Gelb", "green": "Grün",
        "blue": "Blau", "indigo": "Indigo", "violet": "Violett",
        "search_one": " Suchergebnis für ", "search_many": " Suchergebnisse für ",
        "search_none": "Keine Suchergebnisse für ", "search_teaser_aria": "Suchergebnis-Vorschau",
        "copy_code": "In die Zwischenablage kopieren", "copied_code": "Kopiert!",
        "copy_err": "Zwischenablagefehler!", "run_code": "Diesen Code ausführen",
        "undo_code": "Änderungen rückgängig machen", "show_hidden": "Ausgeblendete Zeilen anzeigen", "hide_lines": "Zeilen ausblenden",
        "sc_prologue": "Prolog", "sc_book1": "Buch I", "sc_ch06": "Kap. 06", "sc_glossary": "Glossar",
    },
    "ja": {
        "loading": "{title} を読み込み中...",
        "help_title": "キーボードショートカット",
        "help_nav": "<kbd>←</kbd> または <kbd>→</kbd> で章を移動",
        "help_search": "<kbd>S</kbd> または <kbd>/</kbd> で本書を検索",
        "help_show": "<kbd>?</kbd> でこのヘルプを表示",
        "help_hide": "<kbd>Esc</kbd> でこのヘルプを非表示",
        "mode_label": "外観モード", "auto": "自動", "light": "ライト", "dark": "ダーク",
        "spectrum_label": "光スペクトル", "bands_aria": "スペクトル帯域",
        "min_lbl": "360 nm · 紫外", "max_lbl": "700 nm · 赤", "reset": "既定に戻す",
        "red": "赤", "orange": "橙", "yellow": "黄", "green": "緑",
        "blue": "青", "indigo": "藍", "violet": "紫",
        "search_one": " 件の検索結果: ", "search_many": " 件の検索結果: ",
        "search_none": "検索結果なし: ", "search_teaser_aria": "検索結果の抜粋",
        "copy_code": "クリップボードにコピー", "copied_code": "コピーしました!",
        "copy_err": "クリップボードエラー!", "run_code": "このコードを実行",
        "undo_code": "変更を元に戻す", "show_hidden": "非表示行を表示", "hide_lines": "行を非表示",
        "sc_prologue": "プロローグ", "sc_book1": "第I巻", "sc_ch06": "第06章", "sc_glossary": "用語集",
    },
}

_NON_UPPER_BRAND_LANGS = {"zh-CN", "ja", "ar", "hi"}
_MANIFEST_SHORTCUT_SPECS = (
    ("00-preface.md", "./00-preface.html", "sc_prologue", "Prologue"),
    ("book-i-introduction.md", "./book-i-introduction.html", "sc_book1", "Book I"),
    ("06-three-planes-seven-axes-and-the-non-substitutable-minimum.md", "./06-three-planes-seven-axes-and-the-non-substitutable-minimum.html", "sc_ch06", "Ch. 06"),
    ("appendix-g-glossary.md", "./appendix-g-glossary.html", "sc_glossary", "Glossary"),
)


def _format_brand_upper(title: str, lang: str) -> str:
    return title if lang in _NON_UPPER_BRAND_LANGS else title.upper()


def _localize_mdbook_ui_html(web_dir: str, lang: str, chrome_data: dict | None = None) -> None:
    """Localize static English mdBook UI, loader, help popup, and spectrum popover strings in HTML pages."""
    tr = _MDBOOK_UI_I18N.get(lang)
    if not tr:
        return
    ex = _MDBOOK_UI_EXTRA.get(lang, {})
    brand_title = str((chrome_data or {}).get("main_title") or (chrome_data or {}).get("title") or "Stochology")
    brand_subtitle = str((chrome_data or {}).get("subtitle") or "")
    repls: list[tuple[str, str]] = [
        ('placeholder="Search this book ..."', f'placeholder="{html.escape(tr["search"], quote=True)}"'),
        ('title="Search (`/`)"', f'title="{html.escape(tr["search_tip"], quote=True)}"'),
        ('aria-label="Toggle Searchbar"', f'aria-label="{html.escape(tr["toggle_search"], quote=True)}"'),
        ('aria-label="Table of contents"', f'aria-label="{html.escape(tr["toc"], quote=True)}"'),
        ('title="Toggle Table of Contents"', f'title="{html.escape(tr["toggle_toc"], quote=True)}"'),
        ('aria-label="Toggle Table of Contents"', f'aria-label="{html.escape(tr["toggle_toc"], quote=True)}"'),
        ('title="Previous chapter"', f'title="{html.escape(tr["prev"], quote=True)}"'),
        ('aria-label="Previous chapter"', f'aria-label="{html.escape(tr["prev"], quote=True)}"'),
        ('title="Next chapter"', f'title="{html.escape(tr["next"], quote=True)}"'),
        ('aria-label="Next chapter"', f'aria-label="{html.escape(tr["next"], quote=True)}"'),
        ('title="Git repository"', f'title="{html.escape(tr["git_repo"], quote=True)}"'),
        ('aria-label="Git repository"', f'aria-label="{html.escape(tr["git_repo"], quote=True)}"'),
        ('aria-label="Page navigation"', f'aria-label="{html.escape(tr["page_nav"], quote=True)}"'),
        ('title="Appearance &amp; light spectrum"', f'title="{html.escape(tr["appearance"], quote=True)}"'),
        ('aria-label="Appearance &amp; light spectrum"', f'aria-label="{html.escape(tr["appearance"], quote=True)}"'),
        ('aria-label="Appearance and light spectrum"', f'aria-label="{html.escape(tr["appearance"], quote=True)}"'),
    ]
    if ex:
        repls.extend([
            ('aria-label="Loading Stochology..."', f'aria-label="{html.escape(ex["loading"].format(title=brand_title), quote=True)}"'),
            ('<meta name="apple-mobile-web-app-title" content="Stochology">', f'<meta name="apple-mobile-web-app-title" content="{html.escape(brand_title, quote=True)}">'),
            ('<span class="stoch-loader-title">STOCHOLOGY</span>', f'<span class="stoch-loader-title">{html.escape(_format_brand_upper(brand_title, lang))}</span>'),
            ('<h2 class="mdbook-help-title">Keyboard shortcuts</h2>', f'<h2 class="mdbook-help-title">{html.escape(ex["help_title"])}</h2>'),
            ('<p>Press <kbd>←</kbd> or <kbd>→</kbd> to navigate between chapters</p>', f'<p>{ex["help_nav"]}</p>'),
            ('<p>Press <kbd>S</kbd> or <kbd>/</kbd> to search in the book</p>', f'<p>{ex["help_search"]}</p>'),
            ('<p>Press <kbd>?</kbd> to show this help</p>', f'<p>{ex["help_show"]}</p>'),
            ('<p>Press <kbd>Esc</kbd> to hide this help</p>', f'<p>{ex["help_hide"]}</p>'),
            ('id="stoch-mode-label">Appearance</span>', f'id="stoch-mode-label">{html.escape(ex["mode_label"])}</span>'),
            ('id="mdbook-theme-default_theme" aria-checked="false">Auto</button>', f'id="mdbook-theme-default_theme" aria-checked="false">{html.escape(ex["auto"])}</button>'),
            ('id="mdbook-theme-light" aria-checked="false">Light</button>', f'id="mdbook-theme-light" aria-checked="false">{html.escape(ex["light"])}</button>'),
            ('id="mdbook-theme-dark" aria-checked="false">Dark</button>', f'id="mdbook-theme-dark" aria-checked="false">{html.escape(ex["dark"])}</button>'),
            ('id="stoch-spectrum-label">Light spectrum</label>', f'id="stoch-spectrum-label">{html.escape(ex["spectrum_label"])}</label>'),
            ('id="stoch-spectrum-value">666 nm · Red · T7</span>', f'id="stoch-spectrum-value">666 nm · {html.escape(ex["red"])} · T7</span>'),
            ('aria-label="Spectral bands"', f'aria-label="{html.escape(ex["bands_aria"], quote=True)}"'),
            ('id="stoch-spectrum-min-lbl">360 nm · UV</span>', f'id="stoch-spectrum-min-lbl">{html.escape(ex["min_lbl"])}</span>'),
            ('id="stoch-spectrum-max-lbl">700 nm · Red</span>', f'id="stoch-spectrum-max-lbl">{html.escape(ex["max_lbl"])}</span>'),
            ('id="stoch-spectrum-reset">Reset defaults</button>', f'id="stoch-spectrum-reset">{html.escape(ex["reset"])}</button>'),
        ])
        for band_key, en_band, nm, site in (
            ("violet", "Violet", "360", "T1"),
            ("indigo", "Indigo", "415", "T2"),
            ("blue", "Blue", "455", "T3"),
            ("green", "Green", "525", "T4"),
            ("yellow", "Yellow", "575", "T5"),
            ("orange", "Orange", "635", "T6"),
            ("red", "Red", "700", "T7"),
        ):
            loc_band = html.escape(ex[band_key], quote=True)
            repls.append((f'title="{site} · {nm} nm · {en_band}"', f'title="{site} · {nm} nm · {loc_band}"'))
            repls.append((f'aria-label="{site} {nm} nm {en_band}"', f'aria-label="{site} {nm} nm {loc_band}"'))
    if brand_subtitle:
        repls.append((
            '<span class="stoch-loader-subtitle">THEORY &amp; ETHICS OF STRATEGY UNDER UNCERTAINTY</span>',
            f'<span class="stoch-loader-subtitle">{html.escape(_format_brand_upper(brand_subtitle, lang))}</span>',
        ))
    for dirpath, _, filenames in os.walk(web_dir):
        for fname in filenames:
            if not fname.endswith(".html"):
                continue
            fpath = os.path.join(dirpath, fname)
            with open(fpath, encoding="utf-8") as fh:
                raw = fh.read()
            updated = raw
            for old, new in repls:
                if old in updated:
                    updated = updated.replace(old, new)
            if updated != raw:
                with open(fpath, "w", encoding="utf-8") as fh:
                    fh.write(updated)


def _localize_mdbook_js(web_dir: str, lang: str) -> None:
    """Localize mdBook's generated searcher*.js and book*.js UI strings for a translated edition."""
    ex = _MDBOOK_UI_EXTRA.get(lang)
    if not ex:
        return
    def _js_sq(val: str) -> str:
        return json.dumps(val, ensure_ascii=False)[1:-1].replace("'", "\\'")
    search_repls = (
        (r"' search result for \''", "'" + _js_sq(ex["search_one"]) + r"\''"),
        (r"' search results for \''", "'" + _js_sq(ex["search_many"]) + r"\''"),
        (r"'No search results for \''", "'" + _js_sq(ex["search_none"]) + r"\''"),
        ('aria-label="Search Result Teaser"', f'aria-label="{html.escape(ex["search_teaser_aria"], quote=True)}"'),
    )
    book_repls = (
        ("'Copy to clipboard'", json.dumps(ex["copy_code"], ensure_ascii=False)),
        ("'Copied!'", json.dumps(ex["copied_code"], ensure_ascii=False)),
        ("'Clipboard error!'", json.dumps(ex["copy_err"], ensure_ascii=False)),
        ("'Run this code'", json.dumps(ex["run_code"], ensure_ascii=False)),
        ("'Undo changes'", json.dumps(ex["undo_code"], ensure_ascii=False)),
        ("'Show hidden lines'", json.dumps(ex["show_hidden"], ensure_ascii=False)),
        ('"Show hidden lines"', json.dumps(ex["show_hidden"], ensure_ascii=False)),
        ("'Hide lines'", json.dumps(ex["hide_lines"], ensure_ascii=False)),
    )
    for fname in os.listdir(web_dir):
        fpath = os.path.join(web_dir, fname)
        if not os.path.isfile(fpath) or not fname.endswith(".js"):
            continue
        if fname.startswith("searcher"):
            repls = search_repls
        elif fname.startswith("book"):
            repls = book_repls
        else:
            continue
        with open(fpath, encoding="utf-8") as fh:
            raw = fh.read()
        updated = raw
        for old, new in repls:
            if old in updated:
                updated = updated.replace(old, new)
        if updated != raw:
            with open(fpath, "w", encoding="utf-8") as fh:
                fh.write(updated)


def build_localized_manifest(lang: str, chrome_data: dict, summary_text: str = "") -> dict:
    """Build a localized PWA manifest.webmanifest for a translated edition."""
    base_path = os.path.join(ROOT, "theme", "pwa", "manifest.webmanifest")
    with open(base_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    ex = _MDBOOK_UI_EXTRA.get(lang, {})
    main_title = str(chrome_data.get("main_title") or chrome_data.get("title") or manifest.get("short_name") or "Stochology")
    subtitle = str(chrome_data.get("subtitle") or "").strip()
    lead = str((chrome_data.get("presentation") or {}).get("lead") or "").strip()
    manifest["lang"] = lang
    manifest["dir"] = "rtl" if (lang == "ar" or chrome_data.get("dir") == "rtl") else "ltr"
    manifest["short_name"] = main_title
    manifest["name"] = f"{main_title} — {subtitle}" if subtitle else main_title
    if lead:
        manifest["description"] = lead if len(lead) <= 180 else (lead[:177].rsplit(" ", 1)[0] + "…")
    summary_map: dict[str, str] = {}
    for line in summary_text.splitlines():
        m = re.search(r"\[([^\]]+)\]\(([^)]+)\)", line)
        if m:
            summary_map[m.group(2).lstrip("./")] = m.group(1).strip()
    shortcuts = []
    for src_md, href, short_key, fallback_short in _MANIFEST_SHORTCUT_SPECS:
        sc_short = ex.get(short_key, fallback_short)
        sc_name = summary_map.get(src_md) or sc_short
        shortcuts.append({
            "name": sc_name,
            "short_name": sc_short,
            "url": href,
            "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"}],
        })
    manifest["shortcuts"] = shortcuts
    return manifest


def _restore_stable_web_assets(web_dir: str) -> None:
    """Restore unhashed stable shell, spectral, and theme CSS assets inside a built web dir."""
    for src_path, dst_rel in (
        (os.path.join(ROOT, "mathjax.js"), "mathjax.js"),
        (os.path.join(ROOT, "theme", "pwa", "spectrum.js"), "spectrum.js"),
        (os.path.join(ROOT, "theme", "tokens.css"), os.path.join("theme", "tokens.css")),
        (os.path.join(ROOT, "theme", "book.css"), os.path.join("theme", "book.css")),
    ):
        if os.path.isfile(src_path):
            dst_path = os.path.join(web_dir, dst_rel)
            os.makedirs(os.path.dirname(dst_path), exist_ok=True)
            shutil.copy2(src_path, dst_path)


def _run_step(
    cmd: list[str],
    label: str,
    timeout: int,
    *,
    env: dict[str, str] | None = None,
    expected_path: str | None = None,
) -> str:
    res = subprocess.run(
        cmd,
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if res.returncode != 0 or (expected_path and not os.path.isfile(expected_path)):
        tail = (res.stderr or res.stdout or "")[-2000:]
        raise RuntimeError(f"{label} failed (exit {res.returncode}): {tail}")
    return res.stdout


def _build_one_language(lang: str, out_dir: str, tmp_root: str, web_only: bool = False) -> BuildResult:
    archive_path = os.path.join(EDITIONS_DIR, f"{lang}.tar.xz")
    chrome_path = os.path.join(CHROME_DIR, f"{lang}.json")
    if not os.path.isfile(archive_path):
        raise FileNotFoundError(f"Missing translated edition archive: {archive_path}")
    if not os.path.isfile(chrome_path):
        raise FileNotFoundError(f"Missing chrome JSON file: {chrome_path}")

    with open(chrome_path, encoding="utf-8") as fh:
        chrome_data = json.load(fh)
    book_title = str(chrome_data.get("main_title") or chrome_data.get("title") or "Stochology")

    os.makedirs(tmp_root, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    web_dir = os.path.join(out_dir, lang)
    output_pdf = os.path.join(out_dir, f"stochology-{lang}.pdf")

    work_dir = tempfile.mkdtemp(prefix=f"src-{lang}-", dir=tmp_root)
    tmp_src = os.path.join(work_dir, "src")
    os.makedirs(tmp_src, exist_ok=True)

    t0 = time.monotonic()
    try:
        file_count = _safe_extract_tar_xz(archive_path, tmp_src)
        if file_count < 100 or not os.path.isfile(os.path.join(tmp_src, "SUMMARY.md")):
            raise ValueError(
                f"Archive {archive_path} incomplete ({file_count} files, SUMMARY.md present="
                f"{os.path.isfile(os.path.join(tmp_src, 'SUMMARY.md'))})"
            )

        # Overlay shared non-translated raster plates, webfonts, and site emblems from book-src/.
        for asset_dir in ("plates", "fonts"):
            src_asset_dir = os.path.join(ROOT, "book-src", asset_dir)
            if os.path.isdir(src_asset_dir):
                shutil.copytree(src_asset_dir, os.path.join(tmp_src, asset_dir), dirs_exist_ok=True)
        for asset_file in ("logo.svg", "logo-solid.svg"):
            src_asset_file = os.path.join(ROOT, "book-src", asset_file)
            if os.path.isfile(src_asset_file):
                shutil.copy2(src_asset_file, os.path.join(tmp_src, asset_file))

        env = os.environ.copy()
        env["MDBOOK_BOOK__SRC"] = tmp_src
        env["MDBOOK_BOOK__LANGUAGE"] = lang
        env["MDBOOK_BOOK__TITLE"] = book_title
        if lang == "ar" or chrome_data.get("dir") == "rtl":
            env["MDBOOK_BOOK__TEXT_DIRECTION"] = "rtl"

        _run_step(["mdbook", "build", "-d", web_dir], f"mdbook build for {lang}", 180, env=env)
        _restore_stable_web_assets(web_dir)
        _localize_mdbook_ui_html(web_dir, lang, chrome_data)
        _localize_mdbook_js(web_dir, lang)
        summary_path = os.path.join(tmp_src, "SUMMARY.md")
        summary_text = ""
        if os.path.isfile(summary_path):
            with open(summary_path, encoding="utf-8") as _sf:
                summary_text = _sf.read()
        with open(os.path.join(web_dir, "manifest.webmanifest"), "w", encoding="utf-8") as _mf:
            json.dump(build_localized_manifest(lang, chrome_data, summary_text), _mf, ensure_ascii=False, indent=2)
        if not os.path.isfile(os.path.join(web_dir, "index.html")):
            raise RuntimeError(f"mdbook build produced no index.html in {web_dir}")

        web_bytes = _dir_size_bytes(web_dir)

        pages = 0
        pdf_bytes = 0
        built_pdf_path: str | None = None
        if not web_only:
            pdf_cmd = [
                sys.executable,
                BUILD_PDF_SCRIPT,
                "--lang",
                lang,
                "--src-dir",
                tmp_src,
                "--chrome-json",
                chrome_path,
                web_dir,
                output_pdf,
            ]
            stdout_text = _run_step(
                pdf_cmd,
                f"build_pdf.py for {lang}",
                600,
                expected_path=output_pdf,
            ).strip()
            if stdout_text:
                print(stdout_text, flush=True)

            if m := re.search(r"(\d+)\s+pages,", stdout_text):
                pages = int(m.group(1))
            else:
                with open(output_pdf, "rb") as fh:
                    pages = len(re.findall(rb"/Type\s*/Page(?![sA-Za-z])", fh.read()))

            pdf_bytes = os.path.getsize(output_pdf)
            built_pdf_path = output_pdf

        elapsed_s = time.monotonic() - t0
        return BuildResult(
            lang=lang,
            web_dir=web_dir,
            web_bytes=web_bytes,
            pages=pages,
            pdf_bytes=pdf_bytes,
            elapsed_s=elapsed_s,
            output_pdf=built_pdf_path,
        )
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def _parse_langs(raw: str | None) -> list[str]:
    if not raw or raw.strip().lower() == "all":
        return list(ALL_LANGS)
    requested = [tok.strip() for tok in raw.split(",") if tok.strip()]
    unknown = [lang for lang in requested if lang not in ALL_LANGS]
    if unknown:
        raise ValueError(f"Unknown language code(s): {unknown}. Valid: {', '.join(ALL_LANGS)}")
    return requested


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Build translated Stochology web & PDF editions from translations/editions/<lang>.tar.xz."
    )
    parser.add_argument(
        "--langs",
        default="all",
        help=f"Comma-separated language codes or 'all' (default: all -> {','.join(ALL_LANGS)})",
    )
    parser.add_argument(
        "--out-dir",
        default=os.path.join(ROOT, "book"),
        help="Root output directory for <out-dir>/<lang>/ web sites and stochology-<lang>.pdf files (default: book)",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="Concurrent workers (default: 1; use 1 on desktop to avoid Chromium resource spikes)",
    )
    parser.add_argument(
        "--web-only",
        action="store_true",
        help="Build only the mdBook HTML sites into <out-dir>/<lang>/ without invoking Chromium PDF builds",
    )
    args = parser.parse_args(argv[1:])

    langs = _parse_langs(args.langs)
    out_dir = os.path.abspath(args.out_dir)
    jobs = max(1, args.jobs)

    # Keep temporary unpacked source under ROOT/target/.pdf-work (gitignored).
    tmp_root = os.path.join(ROOT, "target", ".pdf-work")
    os.makedirs(tmp_root, exist_ok=True)

    results: list[BuildResult] = []
    try:
        if jobs == 1 or len(langs) == 1:
            for idx, lang in enumerate(langs):
                if idx > 0 and not args.web_only:
                    time.sleep(5.0)
                results.append(_build_one_language(lang, out_dir, tmp_root, web_only=args.web_only))
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
                futs = {
                    pool.submit(_build_one_language, lang, out_dir, tmp_root, args.web_only): lang
                    for lang in langs
                }
                for fut in concurrent.futures.as_completed(futs):
                    results.append(fut.result())
    finally:
        if os.path.isdir(tmp_root) and not os.listdir(tmp_root):
            shutil.rmtree(tmp_root, ignore_errors=True)

    order_idx = {lang: i for i, lang in enumerate(ALL_LANGS)}
    results.sort(key=lambda r: order_idx.get(r.lang, 999))

    print("\nTranslated Editions Summary")
    print(f"{'Lang':<8} {'Web (MiB)':>10} {'Pages':>7} {'PDF (MiB)':>11} {'Elapsed (s)':>12}  Output")
    print("-" * 82)
    total_web = 0
    total_pdf = 0
    total_elapsed = 0.0
    for r in results:
        w_mib = r.web_bytes / (1024.0 * 1024.0)
        p_mib = r.pdf_bytes / (1024.0 * 1024.0)
        total_web += r.web_bytes
        total_pdf += r.pdf_bytes
        total_elapsed += r.elapsed_s
        target_disp = os.path.relpath(r.output_pdf or r.web_dir, ROOT)
        print(f"{r.lang:<8} {w_mib:>10.2f} {r.pages:>7} {p_mib:>11.2f} {r.elapsed_s:>12.1f}  {target_disp}")

    out_total_bytes = _dir_size_bytes(out_dir) if os.path.isdir(out_dir) else (total_web + total_pdf)
    out_total_mib = out_total_bytes / (1024.0 * 1024.0)
    print("-" * 82)
    print(
        f"{'TOTAL':<8} {total_web / (1024.0 * 1024.0):>10.2f} {sum(r.pages for r in results):>7} "
        f"{total_pdf / (1024.0 * 1024.0):>11.2f} {total_elapsed:>12.1f}  "
        f"(full {os.path.relpath(out_dir, ROOT)}: {out_total_mib:.2f} MiB)"
    )

    if out_total_mib > GITHUB_PAGES_SAFE_MIB:
        print(
            f"ERROR: Combined output directory size {out_total_mib:.2f} MiB exceeds safe GitHub Pages threshold "
            f"({GITHUB_PAGES_SAFE_MIB:.0f} MiB < 1 GiB).",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
