"""Pages statiques d’Esport Signal : une page par info, par jeu, par équipe (FR, EN, AR),
accueils anglais et arabe, À propos, mentions légales, confidentialité et flux RSS.

Appelé par build_site.py. Renvoie la liste des URL à mettre dans le sitemap.
"""
import json, os, re, unicodedata
from html import escape
from email.utils import format_datetime
from datetime import datetime, timezone

SITE = "https://esportsignal.com"

LANGS = ("fr", "en", "ar", "zh")
HOME = {"fr": "/", "en": "/en/", "ar": "/ar/", "zh": "/zh/"}
NEWS_DIR = {"fr": "actu", "en": "en/news", "ar": "ar/news", "zh": "zh/news"}
GAMES_DIR = {"fr": "jeux", "en": "en/games", "ar": "ar/games", "zh": "zh/games"}
TEAMS_DIR = {"fr": "equipes", "en": "en/teams", "ar": "ar/teams", "zh": "zh/teams"}
ABOUT = {"fr": "a-propos.html", "en": "en/about.html", "ar": "ar/about.html", "zh": "zh/about.html"}
FEED = {"fr": "feed.xml", "en": "en/feed.xml", "ar": "ar/feed.xml", "zh": "zh/feed.xml"}
TRANSFERS = {"fr": "transferts.html", "en": "en/transfers.html", "ar": "ar/transfers.html", "zh": "zh/transfers.html"}
CONTACT = {"fr": "contact.html", "en": "en/contact.html", "ar": "ar/contact.html", "zh": "zh/contact.html"}
ICS = {"fr": "calendrier.ics", "en": "en/calendar.ics", "ar": "ar/calendar.ics", "zh": "zh/calendar.ics"}
LEGAL = "mentions-legales.html"
PRIVACY = {"fr": "confidentialite.html", "en": "en/privacy.html"}
LOCALE = {"fr": "fr_FR", "en": "en_US", "ar": "ar_SA", "zh": "zh_CN"}
HTML_LANG = {"fr": "fr", "en": "en", "ar": "ar", "zh": "zh-CN"}
HREFLANG = {"fr": "fr", "en": "en", "ar": "ar", "zh": "zh-Hans"}
SWITCH_LABEL = {"fr": "FR", "en": "EN", "ar": "عربي", "zh": "中文"}

GAME_ORDER = ["CS2", "LoL", "Valorant", "RL", "R6", "Dota2", "CoD", "OW", "Rivals", "Fortnite",
              "Apex", "FC", "FGC", "Mobile", "Next", "Eco"]
GAME_COLOR = {"CS2": "#F59E0B", "LoL": "#C89B3C", "Valorant": "#FF4655", "RL": "#3B82F6", "R6": "#94A3B8",
              "Dota2": "#DC2626", "CoD": "#4D7C0F", "OW": "#F97316", "Rivals": "#DB2777", "Fortnite": "#0891B2",
              "Apex": "#9F1239", "FC": "#0F766E", "FGC": "#B45309", "Mobile": "#059669", "Next": "#A16207",
              "Eco": "#7C6EF5"}
_PROPER = {"CS2": "Counter-Strike 2", "LoL": "League of Legends", "Valorant": "Valorant", "RL": "Rocket League",
           "R6": "Rainbow Six Siege", "Dota2": "Dota 2", "CoD": "Call of Duty", "OW": "Overwatch",
           "Rivals": "Marvel Rivals", "Fortnite": "Fortnite", "Apex": "Apex Legends", "FC": "EA Sports FC"}
GAME_LABEL = {
    "fr": {**_PROPER, "FGC": "Jeux de combat", "Mobile": "Jeux mobiles", "Next": "Nouveaux jeux", "Eco": "Écosystème & business"},
    "en": {**_PROPER, "FGC": "Fighting games", "Mobile": "Mobile games", "Next": "New games", "Eco": "Ecosystem & business"},
    "ar": {**_PROPER, "FGC": "ألعاب القتال", "Mobile": "ألعاب الجوال", "Next": "ألعاب جديدة", "Eco": "المنظومة والأعمال"},
    "zh": {"CS2": "反恐精英2", "LoL": "英雄联盟", "Valorant": "无畏契约", "RL": "火箭联盟", "R6": "彩虹六号：围攻", "Dota2": "DOTA2",
           "CoD": "使命召唤", "OW": "守望先锋", "Rivals": "漫威争锋", "Fortnite": "堡垒之夜", "Apex": "Apex英雄", "FC": "EA SPORTS FC",
           "FGC": "格斗游戏", "Mobile": "手机游戏", "Next": "新游戏", "Eco": "生态与商业"},
}
_GSLUG = {"CS2": "counter-strike-2", "LoL": "league-of-legends", "Valorant": "valorant", "RL": "rocket-league",
          "R6": "rainbow-six-siege", "Dota2": "dota-2", "CoD": "call-of-duty", "OW": "overwatch",
          "Rivals": "marvel-rivals", "Fortnite": "fortnite", "Apex": "apex-legends", "FC": "ea-sports-fc"}
GAME_SLUG = {
    "fr": {**_GSLUG, "FGC": "jeux-de-combat", "Mobile": "jeux-mobiles", "Next": "nouveaux-jeux", "Eco": "ecosysteme-business"},
    "en": {**_GSLUG, "FGC": "fighting-games", "Mobile": "mobile-games", "Next": "new-games", "Eco": "ecosystem-business"},
}
GAME_SLUG["ar"] = GAME_SLUG["en"]
GAME_SLUG["zh"] = GAME_SLUG["en"]

CATS = {
    "fr": {"business": "Business & deals", "transfers": "Transferts", "compet": "Compétitions",
           "regul": "Réglementation", "tech": "Plateformes & jeux", "merch": "Merch & skins"},
    "en": {"business": "Business & deals", "transfers": "Transfers", "compet": "Competitions",
           "regul": "Regulation", "tech": "Platforms & games", "merch": "Merch & skins"},
    "ar": {"business": "الأعمال والصفقات", "transfers": "الانتقالات", "compet": "المنافسات",
           "regul": "التنظيم واللوائح", "tech": "المنصات والألعاب", "merch": "المنتجات والمظاهر"},
    "zh": {"business": "商业与合作", "transfers": "转会", "compet": "赛事", "regul": "监管", "tech": "平台与游戏", "merch": "周边与皮肤"},
}

# Équipes suivies : nom affiché, slug, alias recherchés dans le titre et le résumé français
TEAMS = [
    ("Karmine Corp", "karmine-corp", ["Karmine Corp", "Karmine", "KC"]),
    ("Team Vitality", "team-vitality", ["Vitality"]),
    ("Gentle Mates", "gentle-mates", ["Gentle Mates"]),
    ("G2 Esports", "g2-esports", ["G2"]),
    ("Natus Vincere (NAVI)", "navi", ["NAVI", "Natus Vincere"]),
    ("Team Spirit", "team-spirit", ["Team Spirit", "Spirit"]),
    ("Team Liquid", "team-liquid", ["Team Liquid", "Liquid"]),
    ("Team Falcons", "team-falcons", ["Team Falcons", "Falcons"]),
    ("T1", "t1", ["T1"]),
    ("Solary", "solary", ["Solary"]),
    ("Galions", "galions", ["Galions"]),
    ("FURIA", "furia", ["FURIA"]),
    ("Team Yandex", "team-yandex", ["Team Yandex"]),
    ("OpTic", "optic", ["OpTic"]),
    ("FaZe", "faze", ["FaZe"]),
    ("Fnatic", "fnatic", ["Fnatic"]),
    ("Twisted Minds", "twisted-minds", ["Twisted Minds"]),
    ("Movistar KOI", "movistar-koi", ["Movistar KOI", "KOI"]),
    ("PARIVISION", "parivision", ["PARIVISION", "PVISION"]),
    ("MOUZ", "mouz", ["MOUZ"]),
    ("ZETA DIVISION", "zeta-division", ["ZETA DIVISION"]),
    ("AG.AL", "ag-al", ["AG.AL"]),
]
TEAM_MIN = 3

MONTHS = {
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
}

T = {
    "fr": dict(
        tagline="La veille esport des professionnels", home="Accueil", games="Jeux", teams="Équipes", about="À propos",
        legal="Mentions légales", privacy="Confidentialité", rss="Flux RSS", live="Ouvrir le fil en direct",
        source="Source :", read_on="Lire l’article original sur {s}", take="Notre lecture", signal="Signal fort",
        related="À lire aussi", d_facts="Les faits en détail", d_ctx="Le contexte", d_an="Notre analyse", d_watch="À surveiller", d_thread="Le fil de l’histoire", count="{n} information{s}", all_games="Tous les jeux", all_teams="Toutes les équipes",
        game_h1="{g} : l’actualité esport", game_title="{g} : actualité esport, résultats et mercato | Esport Signal",
        game_desc="Toute l’actualité esport {g} depuis janvier 2026 : résultats, transferts, business et skins, résumés avec un lien vers chaque source.",
        game_intro="{n} informations depuis janvier 2026, de la plus récente à la plus ancienne. Chaque résumé renvoie vers sa source.",
        team_h1="{t} : toute l’actualité esport", team_title="{t} : actualité esport, résultats et mercato | Esport Signal",
        team_desc="Les informations esport sur {t} depuis janvier 2026 : résultats, transferts et business, avec les sources.",
        games_h1="L’actualité esport par jeu", games_title="Actualité esport par jeu | Esport Signal",
        games_desc="Choisissez un jeu pour retrouver toutes ses informations esport depuis janvier 2026.",
        teams_h1="L’actualité esport par équipe", teams_title="Actualité esport par équipe | Esport Signal",
        teams_desc="Karmine Corp, Vitality, Gentle Mates, G2, NAVI… toutes les informations par équipe.",
        mentioned="Équipes citées", lang_name="Français", footer_note="Résumés rédigés par Esport Signal. Les marques citées appartiennent à leurs propriétaires.",
        back="← Retour à l’accueil", feed_title="Esport Signal — l’actualité esport pro",
        feed_desc="Résultats, mercato, business et skins : la veille esport mise à jour trois fois par jour.",
        theme="Changer de thème", langs="Langue",
        follow="Suivre en temps réel :", follow_rss="flux RSS de cette page",
        rss_help="À ajouter dans Feedly, Inoreader, Slack ou Microsoft Teams pour être alerté de chaque nouvelle info.",
        transfers="Transferts", transfers_title="Tableau des transferts esport 2026 | Esport Signal",
        transfers_h1="Tableau des transferts", transfers_desc="Tous les transferts, arrivées et départs suivis par Esport Signal depuis janvier 2026, jeu par jeu, avec les sources.",
        col_date="Date", col_game="Jeu", col_story="Info", col_source="Source", filter_all="Tous les jeux", filter_label="Filtrer par jeu",
        calendar="Calendrier (.ics)", tbc="date exacte à confirmer",
    ),
    "en": dict(
        tagline="Esports intelligence for professionals", home="Home", games="Games", teams="Teams", about="About",
        legal="Legal notice (FR)", privacy="Privacy", rss="RSS feed", live="Open the live feed",
        source="Source:", read_on="Read the original article on {s}", take="Our take", signal="Big story",
        related="Related stories", d_facts="The facts in detail", d_ctx="Background", d_an="Our analysis", d_watch="What to watch", d_thread="How the story unfolded", count="{n} stor{s}", all_games="All games", all_teams="All teams",
        game_h1="{g} esports news", game_title="{g} esports news, results and transfers | Esport Signal",
        game_desc="All the {g} esports news since January 2026: results, transfers, business and skins, summarised with a link to every source.",
        game_intro="{n} stories since January 2026, newest first. Every summary links to its source.",
        team_h1="{t}: all the esports news", team_title="{t} esports news, results and transfers | Esport Signal",
        team_desc="Esports news about {t} since January 2026: results, transfers and business, with sources.",
        games_h1="Esports news by game", games_title="Esports news by game | Esport Signal",
        games_desc="Pick a game to find all its esports news since January 2026.",
        teams_h1="Esports news by team", teams_title="Esports news by team | Esport Signal",
        teams_desc="Karmine Corp, Vitality, Gentle Mates, G2, NAVI… all the news, team by team.",
        mentioned="Teams mentioned", lang_name="English", footer_note="Summaries written by Esport Signal. Trademarks belong to their owners.",
        back="← Back to home", feed_title="Esport Signal — pro esports news",
        feed_desc="Results, transfers, business and skins: esports intelligence updated three times a day.",
        theme="Switch theme", langs="Language",
        follow="Follow in real time:", follow_rss="RSS feed for this page",
        rss_help="Add it to Feedly, Inoreader, Slack or Microsoft Teams to get alerted about every new story.",
        transfers="Transfers", transfers_title="Esports transfer tracker 2026 | Esport Signal",
        transfers_h1="Transfer tracker", transfers_desc="Every transfer, signing and departure tracked by Esport Signal since January 2026, game by game, with sources.",
        col_date="Date", col_game="Game", col_story="Story", col_source="Source", filter_all="All games", filter_label="Filter by game",
        calendar="Calendar (.ics)", tbc="exact date to be confirmed",
    ),
    "ar": dict(
        tagline="رصد الرياضات الإلكترونية للمحترفين", home="الرئيسية", games="الألعاب", teams="الفرق", about="من نحن",
        legal="الإشعار القانوني (بالفرنسية)", privacy="الخصوصية (بالإنجليزية)", rss="موجز RSS", live="افتح الموجز المباشر",
        source="المصدر:", read_on="اقرأ المقال الأصلي على {s}", take="قراءتنا", signal="خبر بارز",
        related="اقرأ أيضًا", d_facts="الوقائع بالتفصيل", d_ctx="السياق", d_an="تحليلنا", d_watch="ما يجب متابعته", d_thread="تسلسل القصة", count="{n} خبر", all_games="كل الألعاب", all_teams="كل الفرق",
        game_h1="أخبار الرياضات الإلكترونية: {g}", game_title="{g}: أخبار ونتائج وانتقالات | Esport Signal",
        game_desc="كل أخبار الرياضات الإلكترونية الخاصة بـ {g} منذ يناير 2026: النتائج والانتقالات والأعمال، مع رابط لكل مصدر.",
        game_intro="{n} خبرًا منذ يناير 2026، من الأحدث إلى الأقدم. كل ملخص يحيل إلى مصدره.",
        team_h1="{t}: كل أخبار الرياضات الإلكترونية", team_title="{t}: أخبار ونتائج وانتقالات | Esport Signal",
        team_desc="أخبار {t} في الرياضات الإلكترونية منذ يناير 2026: النتائج والانتقالات والأعمال مع المصادر.",
        games_h1="الأخبار حسب اللعبة", games_title="أخبار الرياضات الإلكترونية حسب اللعبة | Esport Signal",
        games_desc="اختر لعبة لتجد كل أخبارها منذ يناير 2026.",
        teams_h1="الأخبار حسب الفريق", teams_title="أخبار الرياضات الإلكترونية حسب الفريق | Esport Signal",
        teams_desc="Karmine Corp وVitality وGentle Mates وG2 وNAVI… كل الأخبار فريقًا بفريق.",
        mentioned="الفرق المذكورة", lang_name="العربية", footer_note="ملخصات من تحرير Esport Signal. العلامات التجارية ملك لأصحابها.",
        back="→ العودة إلى الرئيسية", feed_title="Esport Signal — أخبار الرياضات الإلكترونية الاحترافية",
        feed_desc="النتائج والانتقالات والأعمال والمظاهر: رصد يُحدَّث ثلاث مرات يوميًا.",
        theme="تغيير المظهر", langs="اللغة",
        follow="تابع لحظة بلحظة:", follow_rss="موجز RSS لهذه الصفحة",
        rss_help="أضفه إلى Feedly أو Inoreader أو Slack أو Microsoft Teams لتصلك كل الأخبار الجديدة.",
        transfers="الانتقالات", transfers_title="جدول انتقالات الرياضات الإلكترونية 2026 | Esport Signal",
        transfers_h1="جدول الانتقالات", transfers_desc="كل الانتقالات والتعاقدات والرحيلات التي رصدها Esport Signal منذ يناير 2026، لعبةً بلعبة، مع المصادر.",
        col_date="التاريخ", col_game="اللعبة", col_story="الخبر", col_source="المصدر", filter_all="كل الألعاب", filter_label="تصفية حسب اللعبة",
        calendar="التقويم (.ics)", tbc="التاريخ الدقيق لم يُؤكَّد بعد",
    ),
}


T["zh"] = dict(
    tagline="面向从业者的电竞资讯", home="首页", games="游戏", teams="战队", about="关于我们",
    legal="法律声明（法语）", privacy="隐私政策（英语）", rss="RSS订阅", live="打开实时资讯",
    source="来源：", read_on="在{s}阅读原文", take="我们的解读", signal="重磅",
    related="相关阅读", d_facts="事件详情", d_ctx="背景", d_an="深度分析", d_watch="后续看点", d_thread="事件脉络", count="{n}条资讯", all_games="全部游戏", all_teams="全部战队",
    game_h1="{g}电竞资讯", game_title="{g}电竞资讯、赛果与转会 | Esport Signal",
    game_desc="2026年1月以来{g}的全部电竞资讯：赛果、转会、商业与皮肤，每条摘要均附来源链接。",
    game_intro="自2026年1月以来共{n}条资讯，按时间倒序排列。每条摘要均附有来源链接。",
    team_h1="{t}：全部电竞资讯", team_title="{t}电竞资讯、赛果与转会 | Esport Signal",
    team_desc="2026年1月以来关于{t}的电竞资讯：赛果、转会与商业动态，均附来源。",
    games_h1="按游戏浏览电竞资讯", games_title="按游戏浏览电竞资讯 | Esport Signal",
    games_desc="选择一款游戏，查看2026年1月以来的全部电竞资讯。",
    teams_h1="按战队浏览电竞资讯", teams_title="按战队浏览电竞资讯 | Esport Signal",
    teams_desc="Karmine Corp、Vitality、Gentle Mates、G2、NAVI……按战队查看全部资讯。",
    mentioned="相关战队", lang_name="中文", footer_note="摘要由Esport Signal撰写。文中提及的商标归其所有者所有。",
    back="← 返回首页", feed_title="Esport Signal — 专业电竞资讯",
    feed_desc="赛果、转会、商业与皮肤：每天更新三次的电竞资讯。",
    theme="切换主题", langs="语言",
    follow="实时关注：", follow_rss="本页RSS订阅",
    rss_help="可添加到Feedly、Inoreader、Slack或Microsoft Teams，每有新资讯即可收到提醒。",
    transfers="转会", transfers_title="2026电竞转会一览 | Esport Signal",
    transfers_h1="转会一览", transfers_desc="Esport Signal自2026年1月以来追踪的全部转会、加盟与离队，按游戏分类，均附来源。",
    col_date="日期", col_game="游戏", col_story="资讯", col_source="来源", filter_all="全部游戏", filter_label="按游戏筛选",
    calendar="赛事日历（.ics）", tbc="具体日期待定",
)

MV = {
    "fr": dict(off="Officiel", press="Selon la presse", rumor="Rumeur", ext="Prolongation", out="Départ", bench="Mis sur le banc",
               coach="Staff", new="Arrivée", free="Libre", count="{n} mouvements suivis depuis janvier 2026, du plus récent au plus ancien.",
               contact="Contact & support", contact_h1="Contacter le support",
               contact_desc="Une question sur le site ou la newsletter, une erreur à signaler, une demande de partenariat ? Écrivez-nous, nous vous répondrons dès que possible.",
               contact_soon="L’adresse de contact sera bientôt disponible.", contact_write="Écrire au support"),
    "en": dict(off="Official", press="Reported", rumor="Rumour", ext="Extension", out="Departure", bench="Benched",
               coach="Staff", new="Signing", free="Free agent", count="{n} moves tracked since January 2026, newest first.",
               contact="Contact & support", contact_h1="Contact support",
               contact_desc="A question about the site or the newsletter, an error to report, a partnership request? Write to us and we will get back to you as soon as possible.",
               contact_soon="Our contact address will be available soon.", contact_write="Email support"),
    "ar": dict(off="رسمي", press="حسب الإعلام", rumor="شائعة", ext="تمديد", out="رحيل", bench="إلى دكة البدلاء",
               coach="الجهاز الفني", new="انضمام", free="لاعب حر", count="{n} انتقالًا ومستجدًا منذ يناير 2026، من الأحدث إلى الأقدم.",
               contact="التواصل والدعم", contact_h1="تواصل مع الدعم",
               contact_desc="لديك سؤال عن الموقع أو النشرة، أو خطأ تريد الإبلاغ عنه، أو طلب شراكة؟ راسلنا وسنرد عليك في أقرب وقت.",
               contact_soon="سيتوفر عنوان التواصل قريبًا.", contact_write="راسل الدعم"),
    "zh": dict(off="官宣", press="媒体消息", rumor="传闻", ext="续约", out="离队", bench="下放替补",
               coach="教练组", new="加盟", free="自由身", count="自2026年1月以来共追踪{n}条人员变动，按时间倒序排列。",
               contact="联系与支持", contact_h1="联系客服",
               contact_desc="对网站或电子报有疑问、发现错误或有合作意向？请给我们写信，我们会尽快回复。",
               contact_soon="联系邮箱即将公布。", contact_write="发邮件联系客服"),
}


def e(s):
    return escape(str(s), quote=True)


def slugify(s, maxlen=70):
    """Même algorithme que window.PERMALINK côté navigateur (build_site.py)."""
    s = unicodedata.normalize("NFD", str(s).lower())
    s = "".join(c for c in s if not ("\u0300" <= c <= "\u036f"))
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > maxlen:
        s = s[:maxlen]
        i = s.rfind("-")
        if i > 0:
            s = s[:i]
    return s


def F(a, field, lang):
    if lang == "fr":
        return a[field]
    return a.get(f"{field}_{lang}") or a[field]


def deep_get(a, lang):
    d = a.get("deep" if lang == "fr" else f"deep_{lang}")
    return d if isinstance(d, dict) else None


def deep_html(a, lang, t, take, art_teams, arts):
    """Sections détaillées de la page d'une info (faits, contexte, analyse, à surveiller, fil)."""
    d = deep_get(a, lang)
    out = ""
    if d and d.get("facts"):
        out += f'<section class="dsec"><h2>{e(t["d_facts"])}</h2><ul class="facts">' + "".join(f"<li>{e(x)}</li>" for x in d["facts"]) + "</ul></section>"
    if d and d.get("ctx"):
        out += f'<section class="dsec"><h2>{e(t["d_ctx"])}</h2>' + "".join(f"<p>{e(x)}</p>" for x in (d["ctx"] if isinstance(d["ctx"], list) else [d["ctx"]])) + "</section>"
    an = (d or {}).get("analysis") or []
    out += f'<section class="dsec analysis"><h2>{e(t["d_an"] if an else t["take"])}</h2><p class="take-lead">{e(take)}</p>' + "".join(f"<p>{e(x)}</p>" for x in an) + "</section>"
    if d and d.get("watch"):
        out += f'<section class="dsec"><h2>{e(t["d_watch"])}</h2><ul class="watch">' + "".join(f"<li>{e(x)}</li>" for x in d["watch"]) + "</ul></section>"
    # Fil de l'histoire : autres infos sur la même équipe
    mine = {s for s, _ in art_teams.get(a["id"], [])}
    if mine:
        thread = sorted([x for x in arts if x["id"] != a["id"] and mine & {s for s, _ in art_teams.get(x["id"], [])}],
                        key=lambda x: (x["date"], x["id"]), reverse=True)[:6]
        if thread:
            out += f'<section class="dsec"><h2>{e(t["d_thread"])}</h2><ol class="thread">' + "".join(
                f'<li><time datetime="{x["date"]}">{fmt_date(x["date"], lang)}</time><a href="/{article_path(x, lang)}">{e(F(x, "title", lang))}</a></li>'
                for x in thread) + "</ol></section>"
    return out


def article_path(a, lang):
    base = a["title"] if lang == "fr" else (a.get("title_en") or a["title"])
    sl = slugify(base)
    return f'{NEWS_DIR[lang]}/{a["id"]}{"-" + sl if sl else ""}.html'


def game_path(g, lang):
    return f"{GAMES_DIR[lang]}/{GAME_SLUG[lang][g]}.html"


def team_path(slug, lang):
    return f"{TEAMS_DIR[lang]}/{slug}.html"


def fmt_date(iso, lang):
    y, m, d = map(int, iso.split("-"))
    if lang == "en":
        return f"{MONTHS['en'][m-1]} {d}, {y}"
    if lang == "zh":
        return f"{y}年{m}月{d}日"
    return f"{d} {MONTHS[lang][m-1]} {y}"


def count_label(n, lang):
    if lang == "fr":
        return T["fr"]["count"].format(n=n, s="s" if n > 1 else "")
    if lang == "en":
        return T["en"]["count"].format(n=n, s="ies" if n > 1 else "y")
    return T[lang]["count"].format(n=n)


def load_config(root):
    try:
        return json.load(open(os.path.join(root, "config.json"), encoding="utf-8"))
    except FileNotFoundError:
        return {}


# ---------- Gabarit commun ----------

def page(lang, path, title, desc, body, alternates=None, og_type="website", jsonld=None, cfg=None, noindex=False):
    """alternates : dict lang -> chemin (sans / initial) pour hreflang et le sélecteur de langue."""
    t = T[lang]
    url = f"{SITE}/{path}" if path else f"{SITE}/"
    alt = alternates or {lang: path}
    hreflang = "".join(f'<link rel="alternate" hreflang="{HREFLANG[l]}" href="{SITE}/{p}">\n' for l, p in alt.items())
    if "fr" in alt and len(alt) > 1:
        hreflang += f'<link rel="alternate" hreflang="x-default" href="{SITE}/{alt["fr"]}">\n'
    ld = ""
    for obj in (jsonld or []):
        ld += f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")}</script>\n'
    plaus = ""
    if cfg and cfg.get("plausible_domain"):
        plaus = f'<script defer data-domain="{e(cfg["plausible_domain"])}" src="https://plausible.io/js/script.js"></script>\n'
    switch = "".join(
        (f'<a href="/{alt[l]}" hreflang="{l}" lang="{l}"{" aria-current=\"true\" class=\"on\"" if l == lang else ""}>'
         f'{SWITCH_LABEL[l]}</a>')
        for l in LANGS if l in alt)
    privacy_link = PRIVACY.get(lang, PRIVACY["en"])
    nav = (f'<a href="/{GAMES_DIR[lang]}/">{e(t["games"])}</a><a href="/{TEAMS_DIR[lang]}/">{e(t["teams"])}</a>'
           f'<a href="/{TRANSFERS[lang]}">{e(t["transfers"])}</a><a href="/{ABOUT[lang]}">{e(t["about"])}</a>')
    footer = (f'<footer class="pg-foot"><nav>'
              f'<a href="{HOME[lang]}">{e(t["home"])}</a><a href="/{GAMES_DIR[lang]}/">{e(t["games"])}</a>'
              f'<a href="/{TEAMS_DIR[lang]}/">{e(t["teams"])}</a><a href="/{ABOUT[lang]}">{e(t["about"])}</a>'
              f'<a href="/{CONTACT[lang]}">{e(MV[lang]["contact"])}</a>'
              f'<a href="/{LEGAL}">{e(t["legal"])}</a><a href="/{privacy_link}">{e(t["privacy"])}</a>'
              f'<a href="/{TRANSFERS[lang]}">{e(t["transfers"])}</a><a href="/{ICS[lang]}">{e(t["calendar"])}</a>'
              f'<a href="/{FEED[lang]}">{e(t["rss"])}</a></nav>'
              f'<p>© {datetime.now().year} Esport Signal · {e(t["footer_note"])}</p></footer>')
    robots = '<meta name="robots" content="noindex">\n' if noindex else ""
    return (f'<!DOCTYPE html>\n<html lang="{HTML_LANG[lang]}"{" dir=\"rtl\"" if lang == "ar" else ""}>\n<head>\n'
            f'<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            f'<title>{e(title)}</title>\n<meta name="description" content="{e(desc)}">\n{robots}'
            f'<link rel="canonical" href="{url}">\n{hreflang}'
            f'<link rel="alternate" type="application/rss+xml" title="Esport Signal ({lang.upper()})" href="{SITE}/{FEED[lang]}">\n'
            f'<meta property="og:type" content="{og_type}">\n<meta property="og:locale" content="{LOCALE[lang]}">\n'
            f'<meta property="og:site_name" content="Esport Signal">\n<meta property="og:title" content="{e(title)}">\n'
            f'<meta property="og:description" content="{e(desc)}">\n<meta property="og:url" content="{url}">\n'
            f'<meta name="twitter:card" content="summary">\n'
            f'<script>try{{if(localStorage.getItem("es-theme")==="dark")document.documentElement.dataset.theme="dark"}}catch(e){{}}</script>\n'
            f'<link rel="stylesheet" href="/assets/fonts.css">\n<link rel="stylesheet" href="/assets/pages.css">\n'
            f'{ld}{plaus}</head>\n<body>\n'
            f'<header class="pg-head"><a class="logo" href="{HOME[lang]}"><span class="logo-pip"></span>Esport Signal</a>'
            f'<nav class="pg-nav">{nav}</nav>'
            f'<div class="pg-tools"><span class="lang-sw" aria-label="{e(t["langs"])}">{switch}</span>'
            f'<button class="theme-btn" type="button" aria-label="{e(t["theme"])}" onclick="var d=document.documentElement;'
            f'var n=d.dataset.theme===\'dark\'?\'light\':\'dark\';d.dataset.theme=n;try{{localStorage.setItem(\'es-theme\',n)}}catch(e){{}}">'
            f'<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button></div>'
            f'</header>\n<main class="pg">{body}</main>\n{footer}\n</body>\n</html>\n')


def card(a, lang, show_game=True, heading="h2"):
    t = T[lang]
    g = a["game"]
    game = (f'<a class="card-game" href="/{game_path(g, lang)}"><span class="dot" style="background:{GAME_COLOR[g]}"></span>'
            f'{e(GAME_LABEL[lang][g])}</a>') if show_game else ""
    sig = f'<span class="signal">{e(t["signal"])}</span>' if a.get("signal") else ""
    return (f'<article class="card"><div class="card-meta"><span class="tag tag-{a["cat"]}">{e(CATS[lang][a["cat"]])}</span>'
            f'<time class="card-date" datetime="{a["date"]}">{fmt_date(a["date"], lang)}</time>{game}{sig}</div>'
            f'<{heading} class="card-title"><a href="/{article_path(a, lang)}">{e(F(a, "title", lang))}</a></{heading}>'
            f'<p class="card-body">{e(F(a, "body", lang))}</p>'
            f'<p class="card-source">{e(t["source"])} {e(a["source"])}</p></article>')


def crumbs(lang, items):
    """items : liste de (libellé, chemin ou None)."""
    parts = []
    for label, p in items:
        parts.append(f'<a href="/{p}">{e(label)}</a>' if p is not None else f'<span>{e(label)}</span>')
    sep = '<span class="sep">‹</span>' if lang == "ar" else '<span class="sep">›</span>'
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": label, **({"item": f"{SITE}/{p}"} if p is not None else {})}
        for i, (label, p) in enumerate(items)]}
    return f'<nav class="crumbs" aria-label="breadcrumb">{sep.join(parts)}</nav>', ld


def team_chip(name, ghost=None):
    if not name:
        return f'<span class="tchip ghost">{e(ghost or "—")}</span>'
    h = 0
    for c in name:
        h = (h * 31 + ord(c)) % 360
    words = re.sub(r"[^A-Za-z0-9 ]", "", name).split()
    ini = ("".join(w[0] for w in words)[:2].upper()) or name[:1]
    return f'<span class="tchip"><span class="tlogo" style="background:hsl({h} 50% 42%)">{e(ini)}</span>{e(name)}</span>'


def move_item(a, mv, lang):
    M = MV[lang]
    arrow = '<span class="arrow">→</span>'
    if mv.get("t") == "ext":
        path = team_chip(mv.get("to") or mv.get("from")) + f'<span class="mv-ext">⟳ {e(M["ext"])}</span>'
    elif mv.get("t") == "bench":
        path = team_chip(mv.get("from")) + arrow + team_chip(None, M["bench"])
    elif mv.get("t") == "out":
        path = team_chip(mv.get("from")) + arrow + team_chip(None, M["out"])
    else:
        path = (team_chip(mv["from"]) if mv.get("from") else team_chip(None, M["new"])) + arrow + team_chip(mv.get("to"), M["free"])
    st = mv.get("s", "press")
    badge = f'<span class="mv-badge s-{st}">{e(M.get(st, M["press"]))}</span>'
    if mv.get("r") == "coach":
        badge += f'<span class="mv-badge s-coach">{e(M["coach"])}</span>'
    g = a["game"]
    return (f'<li data-game="{g}"><a class="mv" href="/{article_path(a, lang)}">'
            f'<span class="mv-meta"><span class="dot" style="background:{GAME_COLOR[g]}"></span>{e(GAME_LABEL[lang][g])} · '
            f'<time datetime="{a["date"]}">{fmt_date(a["date"], lang)}</time>{badge}</span>'
            f'<span class="mv-main"><strong class="mv-p">{e(mv["p"])}</strong><span class="mv-path">{path}</span></span></a></li>')


def follow_block(lang, feed_path):
    t = T[lang]
    return (f'<p class="follow"><strong>{e(t["follow"])}</strong> <a href="/{feed_path}">{e(t["follow_rss"])}</a>'
            f'<span>{e(t["rss_help"])}</span></p>')


def rss_xml(lang, items_arts, title, desc, self_path, link_path):
    items = ""
    for a in items_arts[:50]:
        y, m, d = map(int, a["date"].split("-"))
        pub = format_datetime(datetime(y, m, d, 8, 0, tzinfo=timezone.utc))
        link = f"{SITE}/{article_path(a, lang)}"
        items += (f"<item><title>{e(F(a, 'title', lang))}</title><link>{link}</link><guid isPermaLink=\"true\">{link}</guid>"
                  f"<pubDate>{pub}</pubDate><category>{e(GAME_LABEL[lang][a['game']])}</category>"
                  f"<description>{e(F(a, 'body', lang))}</description></item>\n")
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
            f'<title>{e(title)}</title><link>{SITE}/{link_path}</link><description>{e(desc)}</description>'
            f'<language>{HTML_LANG[lang]}</language>'
            f'<atom:link href="{SITE}/{self_path}" rel="self" type="application/rss+xml"/>\n{items}</channel>\n</rss>\n')


def _ics_text(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line):
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode("utf-8")) > 74:
            out.append(cur)
            cur = " " + ch
        else:
            cur += ch
    out.append(cur)
    return "\r\n".join(out)


def ics(lang, agenda, stamp):
    t = T[lang]
    from datetime import date, timedelta
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Esport Signal//Calendrier esport//FR", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:" + _ics_text("Esport Signal"), "X-PUBLISHED-TTL:PT8H",
             "REFRESH-INTERVAL;VALUE=DURATION:PT8H"]
    for ev in agenda:
        y, m, d = map(int, ev["date"].split("-"))
        start = date(y, m, d)
        if ev.get("end"):
            y2, m2, d2 = map(int, ev["end"].split("-"))
            end = date(y2, m2, d2) + timedelta(days=1)
        else:
            end = start + timedelta(days=1)
        summary = ev["t"] if lang == "fr" else (ev.get(f"t_{lang}") or ev["t"])
        exact = any(ch.isdigit() for ch in ev.get("d", "1"))
        if not exact:
            summary += f" ({t['tbc']})"
        uid = f"{ev['date']}-{slugify(ev['t'])[:40]}@esportsignal.com"
        lines += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
                  f"DTEND;VALUE=DATE:{end:%Y%m%d}", "SUMMARY:" + _ics_text(summary),
                  "URL:" + ev.get("url", SITE), "DESCRIPTION:" + _ics_text(ev.get("url", "")), "TRANSP:TRANSPARENT", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(l) for l in lines) + "\r\n"


def write(root, path, html):
    full = os.path.join(root, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(html)


# ---------- Construction ----------

def team_matches(arts):
    out = {}
    for name, slug, aliases in TEAMS:
        pat = re.compile(r"(?<![\w.])(" + "|".join(re.escape(x) for x in aliases) + r")(?![\w])")
        lst = [a for a in arts if pat.search(a["title"] + " " + a["body"])]
        if len(lst) >= TEAM_MIN:
            out[slug] = (name, lst)
    return out


def build(root, data):
    cfg = load_config(root)
    arts = sorted(data["articles"], key=lambda a: (a["date"], a["id"]), reverse=True)
    today = data["today"]
    urls = []
    teams = team_matches(arts)
    art_teams = {}
    for slug, (name, lst) in teams.items():
        for a in lst:
            art_teams.setdefault(a["id"], []).append((slug, name))

    # Nettoyage des anciens dossiers générés (titres modifiés -> nouveaux noms de fichiers)
    for d in list(NEWS_DIR.values()) + list(GAMES_DIR.values()) + list(TEAMS_DIR.values()):
        full = os.path.join(root, d)
        if os.path.isdir(full):
            for fn in os.listdir(full):
                if fn.endswith(".html"):
                    os.remove(os.path.join(full, fn))

    publisher = {"@type": "Organization", "name": "Esport Signal", "url": SITE + "/"}

    # 1. Pages par info
    for a in arts:
        alts = {l: article_path(a, l) for l in LANGS}
        same_game = [x for x in arts if x["game"] == a["game"] and x["id"] != a["id"]][:4]
        for lang in LANGS:
            t = T[lang]
            g = a["game"]
            title = F(a, "title", lang)
            body = F(a, "body", lang)
            take = F(a, "take", lang)
            cr, cr_ld = crumbs(lang, [(t["home"], HOME[lang].lstrip("/")), (GAME_LABEL[lang][g], game_path(g, lang)), (title, None)])
            tm = art_teams.get(a["id"], [])
            team_links = ""
            if tm:
                colon = " :" if lang == "fr" else ("：" if lang == "zh" else ":")
                team_links = f'<p class="team-links"><strong>{e(t["mentioned"])}{colon}</strong> '
                team_links += " ".join(f'<a href="/{team_path(s, lang)}">{e(n)}</a>' for s, n in tm) + "</p>"
            sig = f'<span class="signal">{e(t["signal"])}</span>' if a.get("signal") else ""
            rel = "".join(card(x, lang, show_game=False, heading="h3") for x in same_game)
            html_body = (
                f'{cr}<article class="story"><div class="card-meta"><span class="tag tag-{a["cat"]}">{e(CATS[lang][a["cat"]])}</span>'
                f'<time class="card-date" datetime="{a["date"]}">{fmt_date(a["date"], lang)}</time>'
                f'<a class="card-game" href="/{game_path(g, lang)}"><span class="dot" style="background:{GAME_COLOR[g]}"></span>{e(GAME_LABEL[lang][g])}</a>{sig}</div>'
                f'<h1>{e(title)}</h1><p class="story-body lede">{e(body)}</p>'
                + deep_html(a, lang, t, take, art_teams, arts)
                + f'<a class="source-btn" href="{e(a["url"])}" rel="noopener nofollow" target="_blank">{e(t["read_on"].format(s=a["source"]))} ↗</a>'
                f'{team_links}</article>'
                + (f'<section class="related"><h2>{e(t["related"])}</h2>{rel}</section>' if rel else ""))
            ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": title[:110],
                  "description": body, "datePublished": a["date"], "dateModified": a["date"],
                  "inLanguage": HTML_LANG[lang], "mainEntityOfPage": f"{SITE}/{alts[lang]}",
                  "author": publisher, "publisher": publisher, "isBasedOn": a["url"],
                  "articleSection": CATS[lang][a["cat"]], "about": GAME_LABEL[lang][g]}
            desc = body if len(body) <= 160 else body[:157].rsplit(" ", 1)[0] + "…"
            write(root, alts[lang], page(lang, alts[lang], f"{title} | Esport Signal", desc, html_body,
                                         alternates=alts, og_type="article", jsonld=[ld, cr_ld], cfg=cfg))
            urls.append((f"{SITE}/{alts[lang]}", a["date"], "monthly", "0.6"))

    # 2. Pages par jeu + index des jeux
    for lang in LANGS:
        t = T[lang]
        tiles = ""
        for g in GAME_ORDER:
            lst = [a for a in arts if a["game"] == g]
            if not lst:
                continue
            alts = {l: game_path(g, l) for l in LANGS}
            label = GAME_LABEL[lang][g]
            cr, cr_ld = crumbs(lang, [(t["home"], HOME[lang].lstrip("/")), (t["games"], GAMES_DIR[lang] + "/"), (label, None)])
            gteams = [(s, n) for s, (n, tl) in teams.items() if any(x["game"] == g for x in tl)]
            tl_html = ""
            if gteams:
                tl_html = f'<p class="team-links"><strong>{e(t["mentioned"])}{" :" if lang == "fr" else ("：" if lang == "zh" else ":")}</strong> ' + \
                          " ".join(f'<a href="/{team_path(s, lang)}">{e(n)}</a>' for s, n in gteams) + "</p>"
            gfeed = alts[lang][:-5] + ".xml"
            write(root, gfeed, rss_xml(lang, lst, f"Esport Signal — {label}", t["game_desc"].format(g=label), gfeed, alts[lang]))
            body = (f'{cr}<h1 class="pg-h1"><span class="dot big" style="background:{GAME_COLOR[g]}"></span>{e(t["game_h1"].format(g=label))}</h1>'
                    f'<p class="pg-intro">{e(t["game_intro"].format(n=len(lst)))}</p>{follow_block(lang, gfeed)}{tl_html}'
                    + "".join(card(a, lang, show_game=False) for a in lst))
            ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": t["game_h1"].format(g=label),
                  "url": f"{SITE}/{alts[lang]}", "inLanguage": HTML_LANG[lang], "publisher": publisher}
            write(root, alts[lang], page(lang, alts[lang], t["game_title"].format(g=label), t["game_desc"].format(g=label),
                                         body, alternates=alts, jsonld=[ld, cr_ld], cfg=cfg))
            urls.append((f"{SITE}/{alts[lang]}", lst[0]["date"], "daily", "0.8"))
            tiles += (f'<a class="tile" href="/{alts[lang]}"><span class="dot" style="background:{GAME_COLOR[g]}"></span>'
                      f'<span class="tile-name">{e(label)}</span><span class="tile-n">{e(count_label(len(lst), lang))}</span></a>')
        idx = GAMES_DIR[lang] + "/"
        alts = {l: GAMES_DIR[l] + "/" for l in LANGS}
        cr, cr_ld = crumbs(lang, [(t["home"], HOME[lang].lstrip("/")), (t["games"], None)])
        write(root, GAMES_DIR[lang] + "/index.html",
              page(lang, idx, t["games_title"], t["games_desc"],
                   f'{cr}<h1 class="pg-h1">{e(t["games_h1"])}</h1><p class="pg-intro">{e(t["games_desc"])}</p><div class="tiles">{tiles}</div>',
                   alternates=alts, jsonld=[cr_ld], cfg=cfg))
        urls.append((f"{SITE}/{idx}", today, "daily", "0.7"))

    # 3. Pages par équipe + index des équipes
    for lang in LANGS:
        t = T[lang]
        tiles = ""
        for slug, (name, lst) in sorted(teams.items(), key=lambda kv: -len(kv[1][1])):
            alts = {l: team_path(slug, l) for l in LANGS}
            cr, cr_ld = crumbs(lang, [(t["home"], HOME[lang].lstrip("/")), (t["teams"], TEAMS_DIR[lang] + "/"), (name, None)])
            tfeed = alts[lang][:-5] + ".xml"
            write(root, tfeed, rss_xml(lang, lst, f"Esport Signal — {name}", t["team_desc"].format(t=name), tfeed, alts[lang]))
            body = (f'{cr}<h1 class="pg-h1">{e(t["team_h1"].format(t=name))}</h1>'
                    f'<p class="pg-intro">{e(t["game_intro"].format(n=len(lst)))}</p>{follow_block(lang, tfeed)}'
                    + "".join(card(a, lang) for a in lst))
            ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": t["team_h1"].format(t=name),
                  "url": f"{SITE}/{alts[lang]}", "inLanguage": HTML_LANG[lang], "about": {"@type": "SportsTeam", "name": name},
                  "publisher": publisher}
            write(root, alts[lang], page(lang, alts[lang], t["team_title"].format(t=name), t["team_desc"].format(t=name),
                                         body, alternates=alts, jsonld=[ld, cr_ld], cfg=cfg))
            urls.append((f"{SITE}/{alts[lang]}", lst[0]["date"], "daily", "0.7"))
            tiles += (f'<a class="tile" href="/{alts[lang]}"><span class="tile-name">{e(name)}</span>'
                      f'<span class="tile-n">{e(count_label(len(lst), lang))}</span></a>')
        idx = TEAMS_DIR[lang] + "/"
        alts = {l: TEAMS_DIR[l] + "/" for l in LANGS}
        cr, cr_ld = crumbs(lang, [(t["home"], HOME[lang].lstrip("/")), (t["teams"], None)])
        write(root, TEAMS_DIR[lang] + "/index.html",
              page(lang, idx, t["teams_title"], t["teams_desc"],
                   f'{cr}<h1 class="pg-h1">{e(t["teams_h1"])}</h1><p class="pg-intro">{e(t["teams_desc"])}</p><div class="tiles">{tiles}</div>',
                   alternates=alts, jsonld=[cr_ld], cfg=cfg))
        urls.append((f"{SITE}/{idx}", today, "daily", "0.6"))

    # 4. Accueils anglais et arabe (le français est la page principale index.html)
    home_alts = {"fr": "", "en": "en/", "ar": "ar/", "zh": "zh/"}
    for lang in ("en", "ar", "zh"):
        t = T[lang]
        if lang == "en":
            h1, intro = ("Esport Signal — professional esports news",
                         "Results, transfers, business, merch and skins across 16 games, summarised in plain English "
                         "three times a day, with a link to every source. Built for brands, agencies, clubs and journalists.")
            title = "Esport Signal — pro esports news: LoL, CS2, Valorant, Call of Duty and more"
        elif lang == "zh":
            h1, intro = ("Esport Signal — 专业电竞资讯",
                         "涵盖16个项目的赛果、转会、商业动态、周边与皮肤，每天更新三次中文摘要，每条资讯均附来源链接。"
                         "面向品牌、代理公司、俱乐部和媒体从业者。")
            title = "Esport Signal — 专业电竞资讯：英雄联盟、CS2、无畏契约、使命召唤等"
        else:
            h1, intro = ("Esport Signal — أخبار الرياضات الإلكترونية للمحترفين",
                         "النتائج والانتقالات والأعمال والمنتجات والمظاهر في 16 لعبة، بملخصات عربية تُحدَّث ثلاث مرات يوميًا "
                         "مع رابط لكل مصدر. موجهة للعلامات التجارية والوكالات والأندية والصحفيين.")
            title = "Esport Signal — أخبار الرياضات الإلكترونية الاحترافية"
        tiles = "".join(
            f'<a class="tile" href="/{game_path(g, lang)}"><span class="dot" style="background:{GAME_COLOR[g]}"></span>'
            f'<span class="tile-name">{e(GAME_LABEL[lang][g])}</span></a>'
            for g in GAME_ORDER if any(a["game"] == g for a in arts))
        body = (f'<h1 class="pg-h1">{e(h1)}</h1><p class="pg-intro">{e(intro)}</p>'
                f'<p><a class="source-btn" href="/?lang={lang}">{e(t["live"])} →</a></p>'
                f'<h2 class="pg-h2">{e(t["games"])}</h2><div class="tiles">{tiles}</div>'
                + "".join(card(a, lang) for a in arts[:30]))
        ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "Esport Signal", "url": f"{SITE}/{lang}/",
              "inLanguage": HTML_LANG[lang], "description": intro}
        write(root, f"{lang}/index.html", page(lang, f"{lang}/", title, intro, body, alternates=home_alts, jsonld=[ld], cfg=cfg))
        urls.append((f"{SITE}/{lang}/", today, "hourly", "0.9"))

    # 5. À propos, mentions légales, confidentialité
    about_alts = dict(ABOUT)
    for lang in LANGS:
        write(root, ABOUT[lang], page(lang, ABOUT[lang], *ABOUT_TEXT[lang](cfg), alternates=about_alts, cfg=cfg))
        urls.append((f"{SITE}/{ABOUT[lang]}", today, "monthly", "0.4"))
    write(root, LEGAL, page("fr", LEGAL, *legal_text(cfg), cfg=cfg))
    urls.append((f"{SITE}/{LEGAL}", today, "yearly", "0.2"))
    priv_alts = dict(PRIVACY)
    for lang in ("fr", "en"):
        write(root, PRIVACY[lang], page(lang, PRIVACY[lang], *privacy_text(cfg, lang), alternates=priv_alts, cfg=cfg))
        urls.append((f"{SITE}/{PRIVACY[lang]}", today, "yearly", "0.2"))

    # 6. Flux RSS généraux
    for lang in LANGS:
        t = T[lang]
        write(root, FEED[lang], rss_xml(lang, arts, t["feed_title"], t["feed_desc"], FEED[lang], HOME[lang].lstrip("/")))

    # 7. Tableau des transferts (mouvements structurés « Joueur : Équipe A → Équipe B »)
    mv_arts = [a for a in arts if a.get("moves")]
    tr_alts = dict(TRANSFERS)
    for lang in LANGS:
        t = T[lang]
        M = MV[lang]
        games_in = [g for g in GAME_ORDER if any(a["game"] == g for a in mv_arts)]
        opts = f'<option value="">{e(t["filter_all"])}</option>' + "".join(
            f'<option value="{g}">{e(GAME_LABEL[lang][g])}</option>' for g in games_in)
        items = "".join(move_item(a, mv, lang) for a in mv_arts for mv in a["moves"])
        n = sum(len(a["moves"]) for a in mv_arts)
        cr, cr_ld = crumbs(lang, [(t["home"], HOME[lang].lstrip("/")), (t["transfers"], None)])
        tfeed = TRANSFERS[lang][:-5] + ".xml"
        write(root, tfeed, rss_xml(lang, mv_arts, f"Esport Signal — {t['transfers']}", t["transfers_desc"], tfeed, TRANSFERS[lang]))
        body = (f'{cr}<h1 class="pg-h1">{e(t["transfers_h1"])}</h1><p class="pg-intro">{e(t["transfers_desc"])}</p>'
                f'{follow_block(lang, tfeed)}'
                f'<div class="mv-tools"><label class="filter">{e(t["filter_label"])} <select id="gf">{opts}</select></label>'
                f'<span class="mv-count">{e(M["count"].format(n=n))}</span></div>'
                f'<ul class="mv-list">{items}</ul>'
                '<script>document.getElementById("gf").addEventListener("change",function(){var v=this.value;'
                'document.querySelectorAll("li[data-game]").forEach(function(r){r.hidden=!!v&&r.dataset.game!==v;});});</script>')
        ld = {"@context": "https://schema.org", "@type": "Dataset", "name": t["transfers_h1"], "description": t["transfers_desc"],
              "url": f"{SITE}/{TRANSFERS[lang]}", "inLanguage": HTML_LANG[lang], "creator": publisher,
              "dateModified": today}
        write(root, TRANSFERS[lang], page(lang, TRANSFERS[lang], t["transfers_title"], t["transfers_desc"], body,
                                          alternates=tr_alts, jsonld=[ld, cr_ld], cfg=cfg))
        urls.append((f"{SITE}/{TRANSFERS[lang]}", mv_arts[0]["date"] if mv_arts else today, "daily", "0.8"))

    # 7 bis. Contact
    ct_alts = dict(CONTACT)
    email = (cfg or {}).get("contact_email", "")
    for lang in LANGS:
        t = T[lang]
        M = MV[lang]
        cr, cr_ld = crumbs(lang, [(t["home"], HOME[lang].lstrip("/")), (M["contact"], None)])
        action = (f'<p><a class="source-btn" href="mailto:{e(email)}">{e(M["contact_write"])} ✉</a></p><p class="mv-count">{e(email)}</p>'
                  if email else f'<p class="mv-count">{e(M["contact_soon"])}</p>')
        body = f'{cr}<h1 class="pg-h1">{e(M["contact_h1"])}</h1><div class="prose"><p>{e(M["contact_desc"])}</p>{action}</div>'
        write(root, CONTACT[lang], page(lang, CONTACT[lang], f'{M["contact_h1"]} | Esport Signal', M["contact_desc"], body,
                                        alternates=ct_alts, jsonld=[cr_ld], cfg=cfg))
        urls.append((f"{SITE}/{CONTACT[lang]}", today, "yearly", "0.3"))

    # 8. Calendrier à ajouter à son agenda
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    upcoming = [ev for ev in data.get("agenda", []) if (ev.get("end") or ev["date"]) >= today]
    for lang in LANGS:
        write(root, ICS[lang], ics(lang, upcoming, stamp))

    write(root, "assets/pages.css", PAGES_CSS)
    return urls, len(teams)


# ---------- Textes ----------

def _v(cfg, key):
    v = (cfg or {}).get(key, "")
    return e(v) if v else '<span class="todo">[à compléter]</span>'


def _mail(cfg):
    v = (cfg or {}).get("contact_email", "")
    return f'<a href="mailto:{e(v)}">{e(v)}</a>' if v else '<span class="todo">[adresse e-mail à compléter]</span>'


def _about_fr(cfg):
    body = f"""<h1 class="pg-h1">À propos d’Esport Signal</h1>
<div class="prose">
<p>Esport Signal est une veille de l’actualité esport pensée pour celles et ceux qui en font leur métier : marques et annonceurs, agences, clubs, organisateurs, journalistes et investisseurs. L’objectif est simple : savoir en quelques minutes ce qui a vraiment compté dans la journée, la semaine ou le mois, sans parcourir des dizaines de sites.</p>
<h2>Ce que vous trouvez ici</h2>
<ul>
<li>Les résultats des grandes compétitions, les transferts, les accords commerciaux, la réglementation, les sorties de merch et de skins.</li>
<li>Seize univers suivis : League of Legends, Counter-Strike 2, Valorant, Rocket League, Rainbow Six Siege, Dota 2, Call of Duty, Overwatch, Marvel Rivals, Fortnite, Apex Legends, EA Sports FC, les jeux de combat, les jeux mobiles, les nouveaux jeux et l’écosystème business.</li>
<li>Pour chaque information, un résumé factuel, une courte analyse « Notre lecture » et un lien vers la source d’origine.</li>
<li>Trois langues : français, anglais et arabe.</li>
</ul>
<h2>Notre méthode</h2>
<p>Le site est mis à jour trois fois par jour, vers 9 h, 15 h et 23 h (heure de Paris). Les informations viennent de sources identifiées : annonces officielles des éditeurs et organisateurs, Sheep Esports et la presse esport spécialisée. Une information n’est publiée que si une source en ligne l’affirme, et le lien vers cette source est toujours affiché. Les rumeurs sont présentées comme telles.</p>
<p>Les résumés sont rédigés avec nos propres mots ; nous ne reproduisons pas les articles d’origine, que nous vous invitons à lire. La rédaction et les traductions sont réalisées avec l’aide d’outils d’intelligence artificielle, selon des règles strictes : pas d’information sans source, pas de chiffre inventé.</p>
<h2>Une erreur ? Une information à nous signaler ?</h2>
<p>Écrivez-nous : {_mail(cfg)}. Nous corrigeons rapidement toute erreur qui nous est signalée.</p>
</div>"""
    return ("À propos d’Esport Signal : la veille esport des professionnels",
            "Qui sommes-nous, ce que couvre Esport Signal et comment les informations sont sélectionnées et vérifiées.", body)


def _about_en(cfg):
    v = (cfg or {}).get("contact_email", "")
    mail = f'<a href="mailto:{e(v)}">{e(v)}</a>' if v else "the address given in our legal notice"
    body = f"""<h1 class="pg-h1">About Esport Signal</h1>
<div class="prose">
<p>Esport Signal is an esports news watch built for people who work in the industry: brands and advertisers, agencies, clubs, organisers, journalists and investors. The goal is simple: know in a few minutes what really mattered today, this week or this month, without browsing dozens of sites.</p>
<h2>What you will find</h2>
<ul>
<li>Results of major competitions, transfers, commercial deals, regulation, merch and skin releases.</li>
<li>Sixteen areas covered: League of Legends, Counter-Strike 2, Valorant, Rocket League, Rainbow Six Siege, Dota 2, Call of Duty, Overwatch, Marvel Rivals, Fortnite, Apex Legends, EA Sports FC, fighting games, mobile games, new games and the business ecosystem.</li>
<li>For each story, a factual summary, a short “Our take” analysis and a link to the original source.</li>
<li>Three languages: French, English and Arabic.</li>
</ul>
<h2>How we work</h2>
<p>The site is updated three times a day, around 9am, 3pm and 11pm Paris time. Stories come from identified sources: official announcements from publishers and organisers, Sheep Esports and the specialised esports press. A story is only published if an online source states it, and the link to that source is always shown. Rumours are labelled as such.</p>
<p>Summaries are written in our own words; we do not reproduce the original articles, which we encourage you to read. Writing and translation are done with the help of artificial intelligence tools, under strict rules: no story without a source, no invented figures.</p>
<h2>Spotted a mistake?</h2>
<p>Contact us: {mail}. We quickly correct any error reported to us.</p>
</div>"""
    return ("About Esport Signal: esports intelligence for professionals",
            "Who we are, what Esport Signal covers and how stories are selected and checked.", body)


def _about_ar(cfg):
    v = (cfg or {}).get("contact_email", "")
    mail = f'<a href="mailto:{e(v)}">{e(v)}</a>' if v else "العنوان المذكور في الإشعار القانوني"
    body = f"""<h1 class="pg-h1">من نحن</h1>
<div class="prose">
<p>Esport Signal خدمة لرصد أخبار الرياضات الإلكترونية موجهة لمن يعملون في هذا القطاع: العلامات التجارية والمعلنون والوكالات والأندية والمنظمون والصحفيون والمستثمرون. الهدف بسيط: أن تعرف في دقائق ما هو المهم فعلًا اليوم أو هذا الأسبوع أو هذا الشهر، دون تصفح عشرات المواقع.</p>
<h2>ماذا ستجد هنا</h2>
<ul>
<li>نتائج أبرز البطولات، والانتقالات، والصفقات التجارية، واللوائح، وإصدارات المنتجات والمظاهر داخل الألعاب.</li>
<li>ست عشرة فئة: League of Legends وCounter-Strike 2 وValorant وRocket League وRainbow Six Siege وDota 2 وCall of Duty وOverwatch وMarvel Rivals وFortnite وApex Legends وEA Sports FC، إضافة إلى ألعاب القتال وألعاب الجوال والألعاب الجديدة والمنظومة التجارية.</li>
<li>لكل خبر ملخص موضوعي، وتحليل قصير بعنوان «قراءتنا»، ورابط إلى المصدر الأصلي.</li>
<li>ثلاث لغات: الفرنسية والإنجليزية والعربية.</li>
</ul>
<h2>منهجيتنا</h2>
<p>يُحدَّث الموقع ثلاث مرات يوميًا، نحو الساعة 9 صباحًا و3 عصرًا و11 مساءً بتوقيت باريس. تأتي الأخبار من مصادر معروفة: الإعلانات الرسمية للناشرين والمنظمين، وSheep Esports، والصحافة المتخصصة. لا يُنشر خبر إلا إذا أكده مصدر منشور على الإنترنت، ويُعرض رابط المصدر دائمًا. وتُقدَّم الشائعات بوصفها شائعات.</p>
<p>نكتب الملخصات بأسلوبنا الخاص ولا ننسخ المقالات الأصلية، وندعوكم إلى قراءتها. تتم الكتابة والترجمة بمساعدة أدوات الذكاء الاصطناعي وفق قواعد صارمة: لا خبر بلا مصدر، ولا أرقام مختلقة.</p>
<h2>هل لاحظت خطأ؟</h2>
<p>راسلنا: {mail}. نصحح بسرعة أي خطأ يُبلَّغ عنه.</p>
</div>"""
    return ("من نحن — Esport Signal", "من نحن، وما الذي يغطيه Esport Signal، وكيف نختار الأخبار ونتحقق منها.", body)


def _about_zh(cfg):
    v = (cfg or {}).get("contact_email", "")
    mail = f'<a href="mailto:{e(v)}">{e(v)}</a>' if v else f'<a href="/{CONTACT["zh"]}">联系页面</a>'
    body = f"""<h1 class="pg-h1">关于我们</h1>
<div class="prose">
<p>Esport Signal是一项面向电竞从业者的资讯服务，读者包括品牌与广告主、代理公司、俱乐部、赛事主办方、媒体和投资人。我们的目标很简单：让你在几分钟内了解今天、本周或本月真正重要的事情，而不必浏览几十个网站。</p>
<h2>你能在这里看到什么</h2>
<ul>
<li>重大赛事的结果、转会、商业合作、监管动态，以及周边和游戏内皮肤的发布。</li>
<li>覆盖16个领域：英雄联盟、反恐精英2、无畏契约、火箭联盟、彩虹六号：围攻、DOTA2、使命召唤、守望先锋、漫威争锋、堡垒之夜、Apex英雄、EA SPORTS FC，以及格斗游戏、手机游戏、新游戏和商业生态。</li>
<li>每条资讯都包含客观摘要、简短的“我们的解读”和原始来源链接。</li>
<li>提供法语、英语、阿拉伯语和中文四种语言。</li>
</ul>
<h2>我们的方法</h2>
<p>网站每天更新三次，大约在巴黎时间9点、15点和23点。资讯来自明确的来源：游戏厂商和赛事主办方的官方公告、Sheep Esports以及专业电竞媒体。只有在线上来源明确报道的消息才会发布，并始终附上来源链接。传闻会明确标注。</p>
<p>摘要由我们用自己的语言撰写，不转载原文，欢迎你阅读原始文章。写作和翻译借助人工智能工具完成，并遵循严格规则：没有来源不发布，不编造任何数据。</p>
<h2>发现错误？</h2>
<p>请联系我们：{mail}。我们会尽快更正。</p>
</div>"""
    return ("关于Esport Signal：面向从业者的电竞资讯", "我们是谁、Esport Signal报道哪些内容，以及如何挑选和核实资讯。", body)


ABOUT_TEXT = {"fr": _about_fr, "en": _about_en, "ar": _about_ar, "zh": _about_zh}


def legal_text(cfg):
    cfg = cfg or {}
    if cfg.get("editor_type", "particulier") == "particulier":
        who = (f"Le site esportsignal.com est édité par {e(cfg['editor_name'])}, " if cfg.get("editor_name")
               else "Le site esportsignal.com est édité par ")
        editor = (f"<p>{who}un particulier, à titre non professionnel. Conformément à l’article 6, III, 2 de la loi "
                  f"n° 2004-575 du 21 juin 2004 pour la confiance dans l’économie numérique, ses coordonnées complètes ont "
                  f"été communiquées à l’hébergeur du site.</p><p>Contact : {_mail(cfg)}</p>")
    else:
        editor = (f"<p>Le site esportsignal.com est édité par : {_v(cfg, 'editor_name')}<br>"
                  f"Statut : {_v(cfg, 'editor_status')}<br>SIRET : {_v(cfg, 'editor_siret')}<br>"
                  f"Adresse : {_v(cfg, 'editor_address')}<br>Contact : {_mail(cfg)}</p>"
                  f"<p>Directeur ou directrice de la publication : {_v(cfg, 'publication_director')}</p>")
    body = f"""<h1 class="pg-h1">Mentions légales</h1>
<div class="prose">
<h2>Éditeur du site</h2>
{editor}
<h2>Hébergement</h2>
<p>Le site est hébergé par GitHub, Inc. (service GitHub Pages), 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis — <a href="https://github.com" rel="noopener">github.com</a>.</p>
<p>Le nom de domaine est enregistré auprès d’OVH SAS, 2 rue Kellermann, 59100 Roubaix, France.</p>
<h2>Contenus et propriété intellectuelle</h2>
<p>Les résumés, analyses et traductions publiés sur Esport Signal sont rédigés par Esport Signal, avec l’aide d’outils d’intelligence artificielle. Chaque information renvoie vers sa source d’origine ; les articles cités restent la propriété de leurs auteurs et éditeurs. Les noms de jeux, d’équipes, de compétitions et les logos cités appartiennent à leurs propriétaires respectifs et ne sont utilisés qu’à des fins d’information.</p>
<p>Toute reproduction des contenus propres au site est soumise à autorisation préalable, sauf courte citation accompagnée d’un lien vers la page d’origine.</p>
<h2>Responsabilité</h2>
<p>Esport Signal s’efforce de publier des informations exactes et sourcées, mais ne peut garantir l’absence d’erreur. Les liens vers des sites tiers sont fournis pour information ; Esport Signal n’est pas responsable de leur contenu. Pour signaler une erreur : {_mail(cfg)}.</p>
<h2>Données personnelles</h2>
<p>Voir notre <a href="/{PRIVACY["fr"]}">politique de confidentialité</a>.</p>
<h2>Polices de caractères</h2>
<p>Playfair Display, Source Sans 3 et IBM Plex Sans Arabic sont distribuées sous licence SIL Open Font License 1.1 et hébergées sur ce site.</p>
</div>"""
    return ("Mentions légales | Esport Signal", "Mentions légales du site Esport Signal : éditeur, hébergeur, propriété intellectuelle.", body)


def _controller(cfg):
    cfg = cfg or {}
    if cfg.get("editor_type", "particulier") == "particulier":
        return (e(cfg["editor_name"]) + ", " if cfg.get("editor_name") else "L’éditeur du site, ") + "particulier agissant à titre non professionnel"
    return _v(cfg, "editor_name")


def privacy_text(cfg, lang):
    plaus = bool((cfg or {}).get("plausible_domain"))
    if lang == "fr":
        audience = ("<p>Nous mesurons l’audience avec Plausible Analytics, un outil européen qui ne dépose aucun cookie et ne collecte "
                    "aucune donnée personnelle : les statistiques sont agrégées et anonymes.</p>") if plaus else \
                   "<p>Le site n’utilise aucun outil de mesure d’audience, aucun cookie publicitaire et aucun traceur tiers.</p>"
        body = f"""<h1 class="pg-h1">Politique de confidentialité</h1>
<div class="prose">
<p>Esport Signal collecte le minimum de données possible. Cette page explique lesquelles, pourquoi et quels sont vos droits.</p>
<h2>Responsable du traitement</h2>
<p>{_controller(cfg)} — contact : {_mail(cfg)}.</p>
<h2>Lecture du site</h2>
{audience}
<p>Vos préférences d’affichage (thème clair ou sombre, langue) sont enregistrées uniquement dans votre navigateur (stockage local). Elles ne nous sont jamais transmises et vous pouvez les effacer à tout moment depuis les réglages de votre navigateur.</p>
<p>Les polices de caractères sont hébergées sur notre site : aucune requête n’est envoyée à Google Fonts depuis esportsignal.com.</p>
<p>Comme tout hébergeur, GitHub (GitHub Pages) enregistre des journaux techniques, dont l’adresse IP des visiteurs, pour assurer la sécurité du service. Voir la <a href="https://docs.github.com/fr/site-policy/privacy-policies/github-general-privacy-statement" rel="noopener">déclaration de confidentialité de GitHub</a>.</p>
<h2>Newsletter</h2>
<p>Si vous vous inscrivez à la newsletter, nous collectons votre adresse e-mail, avec votre consentement, uniquement pour vous envoyer la newsletter. L’envoi est assuré par {e((cfg or {}).get("newsletter_provider") or "Brevo")} (prestataire français d’e-mailing), qui agit pour notre compte. Vos données sont conservées jusqu’à votre désinscription, possible à tout moment grâce au lien présent dans chaque e-mail. Elles ne sont ni vendues ni cédées.</p>
<h2>Vos droits</h2>
<p>Conformément au RGPD, vous disposez d’un droit d’accès, de rectification, d’effacement, de limitation, d’opposition et de portabilité de vos données. Pour les exercer : {_mail(cfg)}. Vous pouvez aussi adresser une réclamation à la CNIL (<a href="https://www.cnil.fr" rel="noopener">cnil.fr</a>).</p>
<h2>Liens externes</h2>
<p>Chaque information renvoie vers le site de sa source. Ces sites ont leur propre politique de confidentialité.</p>
</div>"""
        return ("Politique de confidentialité | Esport Signal",
                "Quelles données Esport Signal collecte, pourquoi, et comment exercer vos droits.", body)
    v = (cfg or {}).get("contact_email", "")
    mail = f'<a href="mailto:{e(v)}">{e(v)}</a>' if v else "the address given in our legal notice"
    audience = ("<p>We measure traffic with Plausible Analytics, a European tool that sets no cookies and collects no personal "
                "data: statistics are aggregated and anonymous.</p>") if plaus else \
               "<p>The site uses no analytics tool, no advertising cookies and no third-party trackers.</p>"
    body = f"""<h1 class="pg-h1">Privacy policy</h1>
<div class="prose">
<p>Esport Signal collects as little data as possible. This page explains what we collect, why, and your rights. The French version is the reference.</p>
<h2>Browsing the site</h2>
{audience}
<p>Your display preferences (light or dark theme, language) are stored only in your browser (local storage). They are never sent to us and you can delete them at any time in your browser settings.</p>
<p>Fonts are hosted on our own site: no request is sent to Google Fonts from esportsignal.com.</p>
<p>Like any host, GitHub (GitHub Pages) keeps technical logs, including visitors’ IP addresses, to keep the service secure. See <a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement" rel="noopener">GitHub’s privacy statement</a>.</p>
<h2>Newsletter</h2>
<p>If you subscribe to the newsletter, we collect your email address, with your consent, only to send you the newsletter. Emails are sent by {e((cfg or {}).get("newsletter_provider") or "Brevo")} (a French email service provider) on our behalf. Your data is kept until you unsubscribe, which you can do at any time using the link in every email. It is never sold or shared.</p>
<h2>Your rights</h2>
<p>Under the GDPR, you have the right to access, correct, delete, restrict, object to and port your data. To exercise these rights: {mail}. You can also complain to the French data protection authority, the CNIL (<a href="https://www.cnil.fr" rel="noopener">cnil.fr</a>).</p>
</div>"""
    return ("Privacy policy | Esport Signal", "What data Esport Signal collects, why, and how to exercise your rights.", body)


PAGES_CSS = """*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#F5F6FB;--bg2:#FFFFFF;--bg3:#EEF0FA;--border:#E2E5F0;--accent:#6A5AF0;--accent2:#4F3FD6;--text:#171B2E;--muted:#55607A;--dim:#6C7590;
--green:#1D8752;--orange:#C25E12;--blue:#2D6AD2;--purple:#7548DA;--pink:#C2366F;--gold:#946500;--shadow:0 1px 2px rgba(23,27,46,.05),0 4px 14px rgba(23,27,46,.04);color-scheme:light}
:root[data-theme="dark"]{--bg:#0D1117;--bg2:#161B25;--bg3:#1E2535;--border:#252D3F;--accent:#7C6EF5;--accent2:#A89BF7;--text:#EDF0F7;--muted:#8B95AB;--dim:#5A6680;
--green:#4CAF7D;--orange:#E8894A;--blue:#5B9CF6;--purple:#A78BFA;--pink:#E879A0;--gold:#E0B44C;--shadow:none;color-scheme:dark}
body{background:var(--bg);color:var(--text);font-family:'Source Sans 3',sans-serif;font-size:16px;line-height:1.6;min-height:100vh;display:flex;flex-direction:column}
:root[lang="ar"] body{font-family:'IBM Plex Sans Arabic','Source Sans 3',sans-serif}
:root[lang|="zh"] body{font-family:'Source Sans 3','PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans SC','Noto Sans CJK SC',sans-serif}
:root[lang|="zh"] .pg-h1,:root[lang|="zh"] .story h1,:root[lang|="zh"] .card-title,:root[lang|="zh"] .pg-h2,:root[lang|="zh"] .related h2,:root[lang|="zh"] .prose h2,:root[lang|="zh"] .take strong{font-family:'PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans SC','Noto Sans CJK SC',sans-serif;font-weight:700}
:root[lang|="zh"] .card-body,:root[lang|="zh"] .story-body,:root[lang|="zh"] .prose{line-height:1.85}
a{color:inherit}
:focus-visible{outline:2px solid var(--accent2);outline-offset:2px;border-radius:6px}
.pg-head{display:flex;align-items:center;gap:1.2rem;padding:0 1.5rem;height:58px;border-bottom:1px solid var(--border);background:var(--bg);position:sticky;top:0;z-index:10}
.logo{font-family:'Playfair Display',serif;font-size:1.12rem;font-weight:700;display:flex;align-items:center;gap:.55rem;text-decoration:none;white-space:nowrap}
.logo-pip{width:9px;height:9px;border-radius:50%;background:var(--accent);box-shadow:0 0 12px var(--accent)}
.pg-nav{display:flex;gap:1.1rem;font-size:.88rem}
.pg-nav a{color:var(--muted);text-decoration:none}.pg-nav a:hover{color:var(--text)}
.pg-tools{margin-inline-start:auto;display:flex;align-items:center;gap:.7rem}
.lang-sw{display:flex;border:1px solid var(--border);border-radius:999px;padding:2px;background:var(--bg2)}
.lang-sw a{font-size:.75rem;font-weight:600;color:var(--muted);text-decoration:none;padding:.2rem .6rem;border-radius:999px}
.lang-sw a.on{background:var(--accent);color:#fff}
.theme-btn{width:34px;height:34px;border-radius:50%;border:1px solid var(--border);background:var(--bg2);color:var(--muted);cursor:pointer;display:inline-flex;align-items:center;justify-content:center}.theme-btn:hover{color:var(--text)}
.pg{width:100%;max-width:820px;margin:0 auto;padding:1.6rem 1.25rem 4rem;flex:1}
.crumbs{font-size:.8rem;color:var(--dim);margin-bottom:1.2rem;display:flex;flex-wrap:wrap;gap:.4rem}
.crumbs a{color:var(--muted)}
.crumbs span:last-child:not(.sep){color:var(--dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:40ch}
.pg-h1{font-family:'Playfair Display',serif;font-size:1.75rem;font-weight:600;line-height:1.25;display:flex;align-items:center;gap:.6rem}
:root[lang="ar"] .pg-h1,:root[lang="ar"] .story h1,:root[lang="ar"] .card-title,:root[lang="ar"] .pg-h2,:root[lang="ar"] .related h2{font-family:'IBM Plex Sans Arabic',sans-serif;font-weight:700}
.pg-h2{font-family:'Playfair Display',serif;font-size:1.15rem;margin:1.8rem 0 .8rem}
.pg-intro{color:var(--muted);margin:.6rem 0 1.4rem;max-width:68ch}
.dot{width:8px;height:8px;border-radius:50%;display:inline-block;flex-shrink:0}.dot.big{width:12px;height:12px}
.card{display:block;background:var(--bg2);border:1px solid var(--border);border-radius:14px;padding:1.05rem 1.2rem;margin-bottom:.75rem;box-shadow:var(--shadow)}
.card-meta{display:flex;align-items:center;gap:.55rem;margin-bottom:.5rem;flex-wrap:wrap}
.tag{font-size:.7rem;font-weight:600;padding:.18rem .6rem;border-radius:999px}
.tag-business{background:rgba(91,156,246,.14);color:var(--blue)}.tag-transfers{background:rgba(167,139,250,.14);color:var(--purple)}
.tag-compet{background:rgba(76,175,125,.14);color:var(--green)}.tag-regul{background:rgba(232,137,74,.14);color:var(--orange)}
.tag-tech{background:rgba(232,121,160,.14);color:var(--pink)}.tag-merch{background:rgba(224,180,76,.16);color:var(--gold)}
.card-date,.card-game{font-size:.76rem;color:var(--muted)}
.card-game{display:inline-flex;align-items:center;gap:.3rem;text-decoration:none}.card-game:hover{color:var(--text)}
.signal{margin-inline-start:auto;font-size:.7rem;color:var(--orange);background:rgba(232,137,74,.1);border:1px solid rgba(232,137,74,.28);padding:.1rem .55rem;border-radius:999px;font-weight:600}
.card-title{font-family:'Playfair Display',serif;font-size:1.06rem;font-weight:600;line-height:1.4;margin-bottom:.35rem}
.card-title a{text-decoration:none}.card-title a:hover{color:var(--accent2)}
.card-body{font-size:.9rem;color:var(--muted);line-height:1.65}
:root[lang="ar"] .card-body,:root[lang="ar"] .story-body,:root[lang="ar"] .prose{line-height:1.9}
.card-source{font-size:.76rem;color:var(--dim);margin-top:.55rem}
.story h1{font-family:'Playfair Display',serif;font-size:1.85rem;font-weight:600;line-height:1.25;margin:.6rem 0 1rem}
.story-body{font-size:1.05rem;line-height:1.75;max-width:68ch}
.take{background:rgba(124,110,245,.07);border:1px solid rgba(124,110,245,.2);border-radius:12px;padding:1rem 1.1rem;margin-top:1.3rem;color:var(--accent2);line-height:1.65}
.take strong{display:block;font-family:'Playfair Display',serif;color:var(--text);margin-bottom:.3rem}
:root[lang="ar"] .take strong{font-family:'IBM Plex Sans Arabic',sans-serif}
.source-btn{display:inline-flex;align-items:center;gap:.4rem;margin-top:1.3rem;background:var(--accent);color:#fff;text-decoration:none;padding:.6rem 1.15rem;border-radius:999px;font-size:.9rem;font-weight:600}
.source-btn:hover{opacity:.9}
.team-links{margin-top:1.2rem;font-size:.86rem;color:var(--muted);display:flex;flex-wrap:wrap;gap:.35rem .7rem;align-items:baseline}
.team-links a{color:var(--accent2)}
.lede{font-size:1.12rem;color:var(--text)}
.dsec{margin-top:1.8rem;max-width:68ch}
.dsec h2{font-family:'Playfair Display',serif;font-size:1.2rem;font-weight:600;margin-bottom:.6rem}
.dsec p{font-size:1rem;line-height:1.75;margin-bottom:.8rem}
.facts,.watch{padding-inline-start:1.2rem;display:grid;gap:.5rem;line-height:1.65}
.facts li::marker{color:var(--accent2)}
.watch{list-style:none;padding:0}.watch li{padding:.65rem .9rem;border-radius:12px;background:var(--bg2);border:1px solid var(--border)}
.analysis{background:rgba(124,110,245,.06);border:1px solid rgba(124,110,245,.2);border-radius:16px;padding:1.1rem 1.25rem .4rem}
.take-lead{font-weight:600;color:var(--accent2)}
.thread{list-style:none;padding:0;display:grid;gap:.15rem;border-inline-start:2px solid var(--border);padding-inline-start:1rem}
.thread li{display:flex;flex-direction:column;gap:.1rem;padding:.4rem 0}
.thread time{font-size:.78rem;color:var(--muted)}.thread a{color:var(--text);text-decoration:none;font-weight:500}.thread a:hover{color:var(--accent2);text-decoration:underline}
:root[lang="ar"] .dsec h2{font-family:'IBM Plex Sans Arabic',sans-serif;font-weight:700}
:root[lang|="zh"] .dsec h2{font-family:'PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans SC','Noto Sans CJK SC',sans-serif;font-weight:700}
:root[lang="ar"] .dsec p,:root[lang|="zh"] .dsec p{line-height:1.9}
.source-btn{font-size:1rem;padding:.8rem 1.4rem}
.related{margin-top:2.4rem}.related h2{font-family:'Playfair Display',serif;font-size:1.15rem;margin-bottom:.8rem}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:.6rem;margin-bottom:1.6rem}
.tile{display:flex;align-items:center;gap:.55rem;background:var(--bg2);border:1px solid var(--border);border-radius:12px;padding:.75rem .9rem;text-decoration:none;box-shadow:var(--shadow)}
.tile:hover{border-color:rgba(124,110,245,.4)}
.tile-name{font-weight:600;font-size:.92rem}.tile-n{margin-inline-start:auto;font-size:.75rem;color:var(--dim)}
.prose{max-width:68ch}.prose h2{font-family:'Playfair Display',serif;font-size:1.2rem;margin:1.6rem 0 .5rem}
:root[lang="ar"] .prose h2{font-family:'IBM Plex Sans Arabic',sans-serif}
.prose p,.prose ul{margin-bottom:.8rem}.prose ul{padding-inline-start:1.2rem}.prose li{margin-bottom:.35rem}.prose a{color:var(--accent2)}
.follow{background:var(--bg2);border:1px solid var(--border);border-radius:12px;padding:.7rem .95rem;margin:0 0 1.2rem;font-size:.86rem;display:flex;flex-wrap:wrap;gap:.25rem .5rem;align-items:baseline}
.follow a{color:var(--accent2);font-weight:600}.follow span{color:var(--dim);font-size:.8rem;flex-basis:100%}
.filter{display:inline-flex;gap:.5rem;align-items:center;font-size:.86rem;color:var(--muted);margin-bottom:.9rem}
.filter select{font:inherit;padding:.35rem .6rem;border-radius:8px;border:1px solid var(--border);background:var(--bg2);color:var(--text)}
.table-wrap{overflow-x:auto;border:1px solid var(--border);border-radius:12px;background:var(--bg2)}
table.data{border-collapse:collapse;width:100%;font-size:.86rem}
table.data th{text-align:start;font-weight:600;color:var(--muted);background:var(--bg3);padding:.6rem .8rem;font-size:.78rem}
table.data td{padding:.65rem .8rem;border-top:1px solid var(--border);vertical-align:top}
table.data td a{color:var(--text)}table.data td:last-child{white-space:nowrap}table.data td:last-child a{color:var(--muted)}
.nowrap{white-space:nowrap}
.mv-tools{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;margin-bottom:.9rem}.mv-tools .filter{margin:0}
.mv-count{font-size:.82rem;color:var(--muted)}
.mv-list{list-style:none;display:flex;flex-direction:column;gap:.55rem}
.mv{display:flex;flex-direction:column;gap:.45rem;background:var(--bg2);border:1px solid var(--border);border-radius:12px;padding:.75rem .95rem;text-decoration:none;box-shadow:var(--shadow)}
.mv:hover{border-color:rgba(124,110,245,.45)}
.mv-meta{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem;font-size:.76rem;color:var(--muted)}
.mv-badge{font-size:.68rem;font-weight:600;padding:.1rem .5rem;border-radius:999px}
.mv-badge.s-off{background:rgba(76,175,125,.14);color:var(--green)}.mv-badge.s-press{background:rgba(91,156,246,.14);color:var(--blue)}
.mv-badge.s-rumor{background:rgba(232,137,74,.14);color:var(--orange)}.mv-badge.s-coach{background:var(--bg3);color:var(--muted)}
.mv-main{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem}.mv-p{font-size:1rem;min-width:8rem}
.mv-path{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem}
.tchip{display:inline-flex;align-items:center;gap:.4rem;padding:.2rem .65rem .2rem .25rem;border-radius:999px;background:var(--bg);border:1px solid var(--border);font-size:.84rem;font-weight:600}
.tchip.ghost{padding:.2rem .7rem;font-weight:500;color:var(--muted);border-style:dashed;background:transparent}
.tlogo{width:22px;height:22px;border-radius:50%;color:#fff;font-size:.62rem;font-weight:700;display:inline-flex;align-items:center;justify-content:center}
.arrow{color:var(--accent2);font-weight:700}:root[dir="rtl"] .arrow{display:inline-block;transform:scaleX(-1)}
.mv-ext{font-size:.78rem;font-weight:600;color:var(--accent2)}
.todo{background:rgba(232,137,74,.15);color:var(--orange);padding:0 .3rem;border-radius:4px}
.pg-foot{border-top:1px solid var(--border);padding:1.6rem 1.25rem 2.2rem;text-align:center;font-size:.8rem;color:var(--dim)}
.pg-foot nav{display:flex;flex-wrap:wrap;justify-content:center;gap:.4rem 1.1rem;margin-bottom:.7rem}
.pg-foot a{color:var(--muted);text-decoration:none}.pg-foot a:hover{color:var(--text)}
@media (max-width:760px){.pg-nav{display:none}.pg-head{padding:0 1rem}.pg-h1{font-size:1.4rem}.story h1{font-size:1.45rem}.pg{padding:1.2rem 1rem 3rem}}
"""
