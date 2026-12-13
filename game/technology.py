from functools import lru_cache

from .zombie_mode import SURVIVOR_TECH_TREE, ZOMBIE_TECH_TREE

NATIONAL_FOUNDATION_ID = "national_development"

LEGACY_TECH_TREE = (
    {"id": "administration", "name": "Государственное управление", "short": "Управление",
     "cost": 320, "points": 8, "requires": (), "effect": "Производство +8%",
     "position": (0, 0)},
    {"id": "education", "name": "Всеобщее образование", "short": "Образование",
     "cost": 360, "points": 9, "requires": (),
     "effect": "Исследования +50%, сбор налогов −3%",
     "position": (1, 0), "bonuses": {"taxes": -0.03}},
    {"id": "trade_network", "name": "Торговые сети", "short": "Торговля",
     "cost": 380, "points": 9, "requires": (), "effect": "Производство +5%",
     "position": (2, 0)},
    {"id": "military_doctrine", "name": "Военная доктрина", "short": "Доктрина",
     "cost": 420, "points": 10, "requires": (),
     "effect": "Военная сила +8%, содержание армии +3%",
     "position": (3, 0), "bonuses": {"upkeep": 0.03}},
    {"id": "energy", "name": "Национальная энергосеть", "short": "Энергосеть",
     "cost": 350, "points": 9, "requires": (), "effect": "Энергия и электростанции",
     "position": (4, 0)},
    {"id": "logistics", "name": "Государственная логистика", "short": "Логистика",
     "cost": 450, "points": 11, "requires": ("administration",),
     "effect": "Развитие +5", "position": (0, 1)},
    {"id": "welfare", "name": "Общественные службы", "short": "Службы",
     "cost": 500, "points": 12, "requires": ("education",),
     "effect": "Стабильность +8", "position": (1, 1)},
    {"id": "tax_reform", "name": "Налоговая реформа", "short": "Налоговая реформа",
     "cost": 480, "points": 12, "requires": ("trade_network", "administration"),
     "effect": "Сбор налогов +10%", "position": (2, 1)},
    {"id": "tactics", "name": "Общевойсковая подготовка", "short": "Тактика",
     "cost": 520, "points": 13, "requires": ("military_doctrine",),
     "effect": "Военная сила +8%", "position": (3, 1)},
    {"id": "agriculture", "name": "Современное сельское хозяйство", "short": "Аграрный сектор",
     "cost": 460, "points": 11, "requires": ("energy",),
     "effect": "Фермы +6, продовольствие +12", "position": (4, 1)},
    {"id": "industry", "name": "Промышленные стандарты", "short": "Промышленность",
     "cost": 640, "points": 15, "requires": ("logistics",),
     "effect": "Промышленность +8", "position": (0, 2)},
    {"id": "public_health", "name": "Национальная медицина", "short": "Медицина",
     "cost": 620, "points": 15, "requires": ("welfare",),
     "effect": "Здоровье, стабильность и рост населения", "position": (1, 2)},
    {"id": "industrial_trade", "name": "Промышленная торговля", "short": "Экспорт",
     "cost": 680, "points": 16, "requires": ("tax_reform", "industry"),
     "choice_group": "industrial_or_military",
     "effect": "Производство +8%, промышленность +5", "position": (2, 2)},
    {"id": "military_logistics", "name": "Военная логистика", "short": "Снабжение",
     "cost": 720, "points": 17, "requires": ("tactics",),
     "choice_group": "industrial_or_military",
     "effect": "Военная сила +12%, содержание армии +5%",
     "bonuses": {"upkeep": 0.05}, "position": (3, 2)},
    {"id": "mechanized_farming", "name": "Механизация сельского хозяйства",
     "short": "Механизация ферм", "cost": 600, "points": 15,
     "requires": ("agriculture", "industry"),
     "effect": "Фермы +8, продовольствие +15", "position": (4, 2)},
    {"id": "automation", "name": "Промышленная автоматизация", "short": "Автоматизация",
     "cost": 850, "points": 20, "requires": ("industry", "logistics"),
     "effect": "Промышленность +10, производство +7%", "position": (0, 3)},
    {"id": "social_services", "name": "Социальная защита", "short": "Соцзащита",
     "cost": 780, "points": 19, "requires": ("public_health", "administration"),
     "effect": "Стабильность +10, поддержка +12", "position": (1, 3)},
    {"id": "global_market", "name": "Интеграция в мировой рынок", "short": "Мировой рынок",
     "cost": 900, "points": 21, "requires": ("industrial_trade", "tax_reform"),
     "effect": "Производство +12%", "position": (2, 3)},
    {"id": "modern_arms", "name": "Современные вооружения", "short": "Вооружения",
     "cost": 900, "points": 22, "requires": ("military_logistics", "industry"),
     "effect": "Военная сила +15%, содержание армии +5%",
     "bonuses": {"upkeep": 0.05}, "position": (3, 3)},
    {"id": "power_grid", "name": "Объединённая энергосистема", "short": "Энергоблок",
     "cost": 780, "points": 19, "requires": ("energy", "agriculture"),
     "effect": "Электростанции +8, энергия +20", "position": (4, 3)},
    {"id": "industrial_robotics", "name": "Промышленная роботизация", "short": "Роботизация",
     "cost": 1050, "points": 26, "requires": ("automation",),
     "effect": "Производство +10%, содержание +3%",
     "position": (0, 4), "bonuses": {"production": 0.10, "upkeep": 0.03}},
    {"id": "welfare_state", "name": "Государство всеобщего благосостояния", "short": "Благосостояние",
     "cost": 1050, "points": 26, "requires": ("social_services",),
     "effect": "Стабильность и поддержка растут; содержание +6%",
     "position": (1, 4),
     "bonuses": {"stability": 0.025, "support": 0.025, "upkeep": 0.06}},
    {"id": "global_finance", "name": "Международные финансовые рынки", "short": "Финансовые рынки",
     "cost": 1050, "points": 26, "requires": ("global_market",),
     "effect": "Налоговый доход +10%, политическая сила +5%",
     "position": (2, 4), "bonuses": {"taxes": 0.10, "political_power": 0.05}},
    {"id": "armored_warfare", "name": "Механизированная война", "short": "Механизированная война",
     "cost": 1100, "points": 28, "requires": ("modern_arms",),
     "effect": "Военная сила +12%, содержание армии +8%",
     "position": (3, 4), "bonuses": {"military": 0.12, "upkeep": 0.08}},
    {"id": "clean_energy", "name": "Атомная и возобновляемая энергетика", "short": "Новая энергетика",
     "cost": 1050, "points": 26, "requires": ("power_grid",),
     "effect": "Электростанции +8, производство +7%",
     "position": (4, 4), "bonuses": {"production": 0.07}},
    {"id": "national_industry", "name": "Национальные промышленные цепочки", "short": "Промышленные цепочки",
     "cost": 1250, "points": 30, "requires": ("industrial_robotics",),
     "effect": "Промышленность +12, налоговый доход +7%",
     "position": (0, 5), "bonuses": {"taxes": 0.07}},
    {"id": "public_university", "name": "Национальные университеты", "short": "Университеты",
     "cost": 1250, "points": 30, "requires": ("welfare_state",),
     "effect": "Исследования +20%, содержание +3%",
     "position": (1, 5), "bonuses": {"research": 0.20, "upkeep": 0.03}},
    {"id": "trade_blocs", "name": "Международные торговые блоки", "short": "Торговые блоки",
     "cost": 1250, "points": 30, "requires": ("global_finance",),
     "effect": "Производство +8%, недовольство +0,01 в день",
     "position": (2, 5), "bonuses": {"production": 0.08, "unrest": 0.01}},
    {"id": "strategic_deterrence", "name": "Стратегическое сдерживание", "short": "Сдерживание",
     "cost": 1300, "points": 32, "requires": ("armored_warfare",),
     "effect": "Военная сила +10%, военная поддержка +0,02 в день",
     "position": (3, 5), "bonuses": {"military": 0.10, "war_support": 0.02}},
    {"id": "precision_agriculture", "name": "Точное земледелие", "short": "Точное земледелие",
     "cost": 1250, "points": 30, "requires": ("clean_energy",),
     "effect": "Фермы +12, стабильность +0,02 в день",
     "position": (4, 5), "bonuses": {"stability": 0.02, "unrest": -0.02}},
    {"id": "supply_chain", "name": "Автоматизированная логистика", "short": "Умная логистика",
     "cost": 1500, "points": 35, "requires": ("national_industry",),
     "effect": "Производство +12%, недовольство +0,01 в день",
     "position": (0, 6), "bonuses": {"production": 0.12, "unrest": 0.01}},
    {"id": "universal_health", "name": "Всеобщая система здравоохранения", "short": "Здравоохранение",
     "cost": 1500, "points": 35, "requires": ("public_university",),
     "effect": "Здоровье населения, недовольство −0,03 в день",
     "position": (1, 6), "bonuses": {"unrest": -0.03, "population_growth": 0.00002}},
    {"id": "export_dominance", "name": "Экспортное доминирование", "short": "Экспортное влияние",
     "cost": 1500, "points": 35, "requires": ("trade_blocs",),
     "effect": "Производство +12%, военное содержание +4%",
     "position": (2, 6), "bonuses": {"production": 0.12, "upkeep": 0.04}},
    {"id": "total_mobilization", "name": "Тотальная мобилизация", "short": "Тотальная мобилизация",
     "cost": 1650, "points": 40, "requires": ("strategic_deterrence",),
     "effect": "Военная сила +20%, стабильность −0,02 и недовольство +0,025 в день",
     "position": (3, 6),
     "bonuses": {"military": 0.20, "upkeep": 0.15, "stability": -0.02, "unrest": 0.025}},
    {"id": "resource_independence", "name": "Ресурсная независимость", "short": "Автаркия ресурсов",
     "cost": 1500, "points": 35, "requires": ("precision_agriculture",),
     "effect": "Содержание −5%, исследования −5%",
     "position": (4, 6), "bonuses": {"upkeep": -0.05, "research": -0.05}},
    {"id": "resilient_supply", "name": "Устойчивые цепочки поставок", "short": "Устойчивые поставки",
     "cost": 1700, "points": 42, "requires": ("supply_chain",),
     "effect": "Производство +10%, налоговый доход +4%, содержание +4%",
     "position": (0, 7),
     "bonuses": {"production": 0.10, "taxes": 0.04, "upkeep": 0.04}},
    {"id": "national_research", "name": "Национальная научная программа", "short": "Научная программа",
     "cost": 1700, "points": 42, "requires": ("universal_health",),
     "effect": "Исследования +25%, налоговый доход −5%",
     "position": (1, 7), "bonuses": {"research": 0.25, "taxes": -0.05}},
    {"id": "sovereign_trade", "name": "Суверенные торговые сети", "short": "Суверенная торговля",
     "cost": 1750, "points": 43, "requires": ("export_dominance",),
     "effect": "Производство +12%, доход +8%, недовольство +0,015 в день",
     "position": (2, 7),
     "bonuses": {"production": 0.12, "taxes": 0.08, "unrest": 0.015}},
    {"id": "integrated_command", "name": "Объединённое военное командование", "short": "Единое командование",
     "cost": 1800, "points": 45, "requires": ("total_mobilization",),
     "effect": "Военная сила +16%, боеготовность выше, содержание +12%",
     "position": (3, 7),
     "bonuses": {"military": 0.16, "readiness": 0.05, "upkeep": 0.12}},
    {"id": "circular_economy", "name": "Замкнутый ресурсный цикл", "short": "Ресурсный цикл",
     "cost": 1700, "points": 42, "requires": ("resource_independence",),
     "effect": "Содержание −10%, производство −5%",
     "position": (4, 7), "bonuses": {"upkeep": -0.10, "production": -0.05}},
    {"id": "civil_industry", "name": "Переориентация на гражданскую промышленность", "short": "Гражданская промышленность",
     "cost": 2150, "points": 50,
     "requires": ("resilient_supply", "universal_health"),
     "effect": "Промышленность и производство растут, военная сила −4%",
     "position": (0, 8),
     "bonuses": {"industry": 12, "production": 0.10, "military": -0.04}},
    {"id": "defense_research", "name": "Оборонные научные институты", "short": "Оборонная наука",
     "cost": 2200, "points": 52,
     "requires": ("national_research", "strategic_deterrence"),
     "effect": "Военная сила +12%, исследования −8%",
     "position": (1, 8), "bonuses": {"military": 0.12, "research": -0.08}},
    {"id": "market_stability", "name": "Стабилизация мирового рынка", "short": "Стабильный рынок",
     "cost": 2150, "points": 50,
     "requires": ("sovereign_trade", "welfare_state"),
     "effect": "Доход и политическая сила растут, военная сила −8%",
     "position": (2, 8),
     "bonuses": {"taxes": 0.12, "political_power": 0.08, "military": -0.08}},
    {"id": "precision_command", "name": "Высокоточное управление войсками", "short": "Точное командование",
     "cost": 2250, "points": 54,
     "requires": ("integrated_command", "public_university"),
     "effect": "Военная сила и боеготовность растут, стабильность −0,02 в день",
     "position": (3, 8),
     "bonuses": {"military": 0.14, "readiness": 0.05, "stability": -0.02}},
    {"id": "green_autonomy", "name": "Энергетическая автономия", "short": "Энергетическая автономия",
     "cost": 2150, "points": 50,
     "requires": ("circular_economy", "precision_agriculture"),
     "effect": "Производство +10%, содержание ниже, исследования −4%",
     "position": (4, 8),
     "bonuses": {"production": 0.10, "upkeep": -0.06, "research": -0.04}},
    {"id": "automated_resilience", "name": "Автоматизированная устойчивость", "short": "Автоматизированная устойчивость",
     "cost": 2700, "points": 62,
     "requires": ("civil_industry", "green_autonomy"),
     "effect": "Производство +15%, содержание +8%, недовольство +0,015 в день",
     "position": (0, 9),
     "bonuses": {"production": 0.15, "upkeep": 0.08, "unrest": 0.015}},
    {"id": "social_compact", "name": "Национальный общественный договор", "short": "Общественный договор",
     "cost": 2650, "points": 60,
     "requires": ("market_stability", "defense_research"),
     "effect": "Стабильность, поддержка и исследования растут, военная сила −10%",
     "position": (1, 9),
     "bonuses": {"stability": 0.04, "support": 0.04, "research": 0.10, "military": -0.10}},
    {"id": "global_standards", "name": "Единые стандарты торговли", "short": "Мировые стандарты",
     "cost": 2700, "points": 62,
     "requires": ("market_stability", "green_autonomy"),
     "effect": "Доход и производство растут, содержание +4%",
     "position": (2, 9),
     "bonuses": {"taxes": 0.12, "production": 0.08, "upkeep": 0.04}},
    {"id": "strategic_arsenal", "name": "Стратегический арсенал", "short": "Стратегический арсенал",
     "cost": 2800, "points": 65,
     "requires": ("precision_command", "defense_research"),
     "effect": "Военная сила и боеготовность растут, содержание +16%",
     "position": (3, 9),
     "bonuses": {"military": 0.18, "readiness": 0.05, "upkeep": 0.16}},
    {"id": "future_energy", "name": "Энергетика следующего поколения", "short": "Энергетика будущего",
     "cost": 2700, "points": 62,
     "requires": ("green_autonomy", "civil_industry"),
     "effect": "Производство и исследования растут, содержание ниже",
     "position": (4, 9),
     "bonuses": {"production": 0.12, "research": 0.06, "upkeep": -0.08}},
    {"id": "green_transition", "name": "Зелёный промышленный переход", "short": "Зелёный переход",
     "cost": 3200, "points": 78,
     "requires": ("civil_industry", "future_energy"),
     "choice_group": "late_national_model",
     "effect": "Производство +12%, недовольство −0,02 в день, военная сила −8%",
     "position": (0, 10),
     "bonuses": {"production": 0.12, "unrest": -0.02, "military": -0.08}},
    {"id": "market_consolidation", "name": "Мировая финансовая интеграция", "short": "Финансовая интеграция",
     "cost": 3200, "points": 78,
     "requires": ("market_stability", "global_standards"),
     "choice_group": "late_national_model",
     "effect": "Налоговый доход +16%, исследования +8%, недовольство +0,025 в день",
     "position": (2, 10),
     "bonuses": {"taxes": 0.16, "research": 0.08, "unrest": 0.025}},
    {"id": "defense_first", "name": "Приоритет национальной обороны", "short": "Оборонный приоритет",
     "cost": 3400, "points": 82,
     "requires": ("strategic_arsenal", "integrated_command"),
     "choice_group": "late_national_model",
     "effect": "Военная сила +18%, содержание +15%, стабильность −0,025 в день",
     "position": (4, 10),
     "bonuses": {"military": 0.18, "upkeep": 0.15, "stability": -0.025}},
    {"id": "resilient_cities", "name": "Устойчивые города", "short": "Устойчивые города",
     "cost": 3900, "points": 90, "requires": ("green_transition",),
     "effect": "Стабильность +0,035 в день, доход −6%",
     "position": (0, 11),
     "bonuses": {"stability": 0.035, "taxes": -0.06, "unrest": -0.02}},
    {"id": "social_investment", "name": "Общественные инвестиции", "short": "Социальные инвестиции",
     "cost": 4500, "points": 105, "requires": ("resilient_cities",),
     "effect": "Поддержка и стабильность растут, производство −5%",
     "position": (0, 12),
     "bonuses": {"support": 0.04, "stability": 0.03, "production": -0.05}},
    {"id": "global_innovation", "name": "Глобальная инновационная сеть", "short": "Инновационная сеть",
     "cost": 3900, "points": 90, "requires": ("market_consolidation",),
     "effect": "Исследования +20%, производство +8%, содержание +6%",
     "position": (2, 11),
     "bonuses": {"research": 0.20, "production": 0.08, "upkeep": 0.06}},
    {"id": "credit_deregulation", "name": "Дерегулирование кредита", "short": "Свободный кредит",
     "cost": 4500, "points": 105, "requires": ("global_innovation",),
     "effect": "Налоговый доход +14%, стабильность −0,025 в день",
     "position": (2, 12),
     "bonuses": {"taxes": 0.14, "stability": -0.025, "unrest": 0.02}},
    {"id": "strategic_reserves", "name": "Стратегические резервы", "short": "Стратегические резервы",
     "cost": 4000, "points": 94, "requires": ("defense_first",),
     "effect": "Боеготовность и сила армии выше, доход −8%",
     "position": (4, 11),
     "bonuses": {"military": 0.10, "readiness": 0.06, "taxes": -0.08}},
    {"id": "permanent_mobilization", "name": "Постоянная мобилизация", "short": "Постоянная мобилизация",
     "cost": 4700, "points": 110, "requires": ("strategic_reserves",),
     "effect": "Военная сила +20%, содержание +20%, недовольство +0,03 в день",
     "position": (4, 12),
     "bonuses": {"military": 0.20, "upkeep": 0.20, "unrest": 0.03}},
    {"id": "naval_transport", "name": "Морская логистика", "short": "Транспортный флот",
     "cost": 1100, "points": 28, "requires": (),
     "effect": "Открывает строительство транспортных кораблей",
     "position": (5, 0)},
    {"id": "naval_landing_craft", "name": "Десантные корабли", "short": "Десантный флот",
     "cost": 1750, "points": 42, "requires": ("naval_transport",),
     "effect": "Открывает корабли увеличенной вместимости",
     "position": (5, 1)},
)

TECH_TREE = (
    {
        "id": NATIONAL_FOUNDATION_ID,
        "name": "Развитие государства",
        "short": "Развитие",
        "cost": 320,
        "points": 8,
        "requires": (),
        "effect": "Производство +2%, исследования +2%, доход +2%, стабильность и политическая власть растут; сдерживание угроз +10%",
        "position": (3, 0),
        "national_root": True,
        "bonuses": {
            "production": 0.02,
            "research": 0.02,
            "taxes": 0.02,
            "stability": 0.01,
            "political_power": 0.02,
            "war_deterrence": 0.10,
        },
    },
    {
        "id": "politics_civic_reform", "name": "Гражданские институты",
        "short": "Институты", "cost": 420, "points": 10,
        "requires": (NATIONAL_FOUNDATION_ID,),
        "effect": "Поддержка правительства +3%, политическая власть +4%",
        "position": (0, 1), "national_branch_root": True,
        "bonuses": {"support": 0.03, "political_power": 0.04},
    },
    {
        "id": "politics_public_support", "name": "Общественный диалог",
        "short": "Диалог", "cost": 650, "points": 15,
        "requires": ("politics_civic_reform",),
        "effect": "Поддержка +5%, недовольство −0,015 в день",
        "position": (0, 2),
        "bonuses": {"support": 0.05, "unrest": -0.015},
    },
    {
        "id": "politics_ideological_unity", "name": "Национальное согласие",
        "short": "Согласие", "cost": 900, "points": 21,
        "requires": ("politics_public_support",),
        "effect": "Стабильность +0,02 в день, поддержка +4%",
        "position": (0, 3),
        "bonuses": {"stability": 0.02, "support": 0.04},
    },
    {
        "id": "politics_welfare_program", "name": "Общественные гарантии",
        "short": "Гарантии", "cost": 1250, "points": 29,
        "requires": ("politics_ideological_unity",),
        "choice_group": "political_model",
        "effect": "Недовольство −0,025 в день, поддержка +5%, содержание +3%",
        "position": (0, 4),
        "bonuses": {"unrest": -0.025, "support": 0.05, "upkeep": 0.03},
    },
    {
        "id": "politics_state_centralization",
        "name": "Централизация управления", "short": "Централизация",
        "cost": 1250, "points": 29,
        "requires": ("politics_ideological_unity",),
        "choice_group": "political_model",
        "effect": "Политическая власть +10%, стабильность +0,01, поддержка −3%",
        "position": (0, 5),
        "bonuses": {
            "political_power": 0.10, "stability": 0.01, "support": -0.03,
        },
    },
    {
        "id": "politics_public_services", "name": "Сильное гражданское общество",
        "short": "Гражданское общество", "cost": 1800, "points": 42,
        "requires": ("politics_welfare_program",),
        "effect": "Недовольство −0,03, стабильность +0,02, производство −3%",
        "position": (0, 6),
        "bonuses": {
            "unrest": -0.03, "stability": 0.02, "production": -0.03,
        },
    },
    {
        "id": "factory_standardization", "name": "Промышленные стандарты",
        "short": "Стандарты", "cost": 420, "points": 10,
        "requires": (NATIONAL_FOUNDATION_ID,),
        "effect": "Эффективность заводов +5%, скорость строительства +5%",
        "position": (1, 1), "national_branch_root": True,
        "bonuses": {"factory_output": 0.05, "construction_speed": 0.05},
    },
    {
        "id": "factory_mass_production", "name": "Массовое производство",
        "short": "Массовый выпуск", "cost": 680, "points": 16,
        "requires": ("factory_standardization",),
        "effect": "Эффективность заводов +8%, производство +3%",
        "position": (1, 2),
        "bonuses": {"factory_output": 0.08, "production": 0.03},
    },
    {
        "id": "factory_building_lines", "name": "Поточные стройки",
        "short": "Поточные стройки", "cost": 950, "points": 22,
        "requires": ("factory_mass_production",),
        "effect": "Строительство быстрее на 15%, цена построек ниже на 8%",
        "position": (1, 3),
        "bonuses": {"construction_speed": 0.15, "building_cost": -0.08},
    },
    {
        "id": "factory_expansion", "name": "Расширение заводских районов",
        "short": "Расширение заводов", "cost": 1350, "points": 31,
        "requires": ("factory_building_lines",),
        "effect": "Лимит заводов в регионе +1; производство +4%",
        "position": (1, 4),
        "bonuses": {"factory_capacity": 1, "production": 0.04},
    },
    {
        "id": "factory_supply_network", "name": "Военно-промышленная логистика",
        "short": "Логистика снабжения", "cost": 1750, "points": 41,
        "requires": ("factory_expansion",),
        "effect": "Выпуск снабжения +25%, содержание армии +3%",
        "position": (1, 5),
        "bonuses": {"supply_output": 0.25, "upkeep": 0.03},
    },
    {
        "id": "factory_automation", "name": "Автоматизация производства",
        "short": "Автоматизация", "cost": 2300, "points": 54,
        "requires": ("factory_supply_network",),
        "effect": "Эффективность заводов +12%, лимит заводов +1, недовольство +0,01",
        "position": (1, 6),
        "bonuses": {
            "factory_output": 0.12, "factory_capacity": 1, "unrest": 0.01,
        },
    },
    {
        "id": "economy_market_reform", "name": "Национальный рынок",
        "short": "Национальный рынок", "cost": 420, "points": 10,
        "requires": (NATIONAL_FOUNDATION_ID,),
        "effect": "Доход +4%, экономическая устойчивость +3%",
        "position": (2, 1), "national_branch_root": True,
        "bonuses": {"taxes": 0.04, "economic_stability": 0.03},
    },
    {
        "id": "economy_taxation", "name": "Сбалансированная налоговая система",
        "short": "Налоговая система", "cost": 700, "points": 16,
        "requires": ("economy_market_reform",),
        "effect": "Доход +8%, недовольство +0,01 в день",
        "position": (2, 2),
        "bonuses": {"taxes": 0.08, "unrest": 0.01},
    },
    {
        "id": "economy_resilience", "name": "Резерв экономической устойчивости",
        "short": "Резерв устойчивости", "cost": 1050, "points": 24,
        "requires": ("economy_taxation",),
        "effect": "Экономическое здоровье +8 пунктов, стабильность +0,01",
        "position": (2, 3),
        "bonuses": {"economic_stability": 0.08, "stability": 0.01},
    },
    {
        "id": "economy_food_import", "name": "Импорт продовольствия",
        "short": "Импорт продовольствия", "cost": 1400, "points": 33,
        "requires": ("economy_resilience",),
        "choice_group": "food_trade_policy",
        "effect": "Продовольственный баланс +0,25 в день, содержание +3%",
        "position": (2, 4),
        "bonuses": {"food_balance": 0.25, "upkeep": 0.03},
    },
    {
        "id": "economy_food_export", "name": "Экспорт продовольствия",
        "short": "Экспорт продовольствия", "cost": 1400, "points": 33,
        "requires": ("economy_resilience",),
        "choice_group": "food_trade_policy",
        "effect": "Доход +8%, продовольственный баланс −0,15 в день",
        "position": (2, 5),
        "bonuses": {"taxes": 0.08, "food_balance": -0.15},
    },
    {
        "id": "economy_reserve_fund", "name": "Фонд национальных инвестиций",
        "short": "Фонд инвестиций", "cost": 1950, "points": 46,
        "requires": ("economy_food_import",),
        "effect": "Дополнительный доход $0,5 в день, экономическая устойчивость +5%",
        "position": (2, 6),
        "bonuses": {"daily_income": 0.5, "economic_stability": 0.05},
    },
    {
        "id": "development_infrastructure", "name": "Единая инфраструктура",
        "short": "Инфраструктура", "cost": 420, "points": 10,
        "requires": (NATIONAL_FOUNDATION_ID,),
        "effect": "Развитие +6, производство +3%",
        "position": (3, 1), "national_branch_root": True,
        "bonuses": {"production": 0.03},
        "immediate": {"development": 6},
    },
    {
        "id": "development_public_services", "name": "Общественные услуги",
        "short": "Общественные услуги", "cost": 720, "points": 17,
        "requires": ("development_infrastructure",),
        "effect": "Стабильность +4, поддержка +3%",
        "position": (3, 2),
        "immediate": {"stability": 4},
        "bonuses": {"support": 0.03},
    },
    {
        "id": "development_diplomacy", "name": "Оборонная дипломатия",
        "short": "Оборонная дипломатия", "cost": 1150, "points": 27,
        "requires": ("development_public_services",),
        "effect": "Сдерживание вероятности нападения +20%, стабильность +0,01",
        "position": (3, 3),
        "bonuses": {"war_deterrence": 0.20, "stability": 0.01},
    },
    {
        "id": "development_integration", "name": "Национальная интеграция",
        "short": "Интеграция", "cost": 1550, "points": 36,
        "requires": ("development_diplomacy",),
        "effect": "Исследования +5%, доход +4%, политическая власть +4%",
        "position": (3, 4),
        "bonuses": {
            "research": 0.05, "taxes": 0.04, "political_power": 0.04,
        },
    },
    {
        "id": "development_resilience", "name": "Устойчивое развитие",
        "short": "Устойчивое развитие", "cost": 2050, "points": 48,
        "requires": ("development_integration",),
        "effect": "Экономическая устойчивость +6%, производство +4%",
        "position": (3, 5),
        "bonuses": {"economic_stability": 0.06, "production": 0.04},
    },
    {
        "id": "army_professionalization", "name": "Профессиональная армия",
        "short": "Профессиональная армия", "cost": 420, "points": 10,
        "requires": (NATIONAL_FOUNDATION_ID,),
        "effect": "Подготовка дивизий быстрее на 8%, атака и оборона +2%",
        "position": (4, 1), "national_branch_root": True,
        "bonuses": {
            "division_training_speed": 0.08,
            "division_attack": 0.02,
            "division_defense": 0.02,
        },
    },
    {
        "id": "army_officer_training", "name": "Школа офицерского состава",
        "short": "Офицерский состав", "cost": 720, "points": 17,
        "requires": ("army_professionalization",),
        "effect": "Подготовка дивизий быстрее на 15%, готовность армии +3%",
        "position": (4, 2),
        "bonuses": {"division_training_speed": 0.15, "readiness": 0.03},
    },
    {
        "id": "army_firepower", "name": "Современная огневая подготовка",
        "short": "Огневая подготовка", "cost": 1050, "points": 25,
        "requires": ("army_officer_training",),
        "effect": "Атака дивизий +8%, оборона +3%",
        "position": (4, 3),
        "bonuses": {"division_attack": 0.08, "division_defense": 0.03},
    },
    {
        "id": "army_supply_discipline", "name": "Армейская система снабжения",
        "short": "Армейское снабжение", "cost": 1400, "points": 33,
        "requires": ("army_firepower",),
        "effect": "Потребление снабжения −18%, выпуск снабжения +8%",
        "position": (4, 4),
        "bonuses": {"supply_use": -0.18, "supply_output": 0.08},
    },
    {
        "id": "army_motorization", "name": "Моторизация армии",
        "short": "Моторизация", "cost": 1800, "points": 42,
        "requires": ("army_supply_discipline",),
        "effect": "Движение дивизий быстрее на 25%, снабжение дороже на 3%",
        "position": (4, 5),
        "bonuses": {"movement_speed": 0.25, "upkeep": 0.03},
    },
    {
        "id": "army_winter_doctrine", "name": "Зимняя подготовка",
        "short": "Зимняя подготовка", "cost": 2200, "points": 52,
        "requires": ("army_motorization",),
        "effect": "Сопротивление зимним штрафам +50%, оборона +3%",
        "position": (4, 6),
        "bonuses": {"winter_resistance": 0.5, "division_defense": 0.03},
    },
    {
        "id": "army_armored_corps", "name": "Бронетанковые соединения",
        "short": "Бронетанковые части", "cost": 2700, "points": 64,
        "requires": ("army_winter_doctrine",),
        "effect": "Открывает танковые дивизии; атака дивизий +5%",
        "position": (4, 7), "unlock_unit": "armor",
        "bonuses": {"division_attack": 0.05},
    },
    {
        "id": "army_infantry_firepower", "name": "Пехотное вооружение",
        "short": "Пехотное вооружение", "cost": 1500, "points": 36,
        "requires": ("army_armored_corps",),
        "effect": "Пехота: атака +0,8, здоровье +5%",
        "position": (4, 8),
        "unit_bonuses": {"infantry": {"attack": 0.8, "health": 0.05}},
    },
    {
        "id": "army_infantry_protection", "name": "Полевые укрепления",
        "short": "Укрепления", "cost": 1850, "points": 44,
        "requires": ("army_infantry_firepower",),
        "effect": "Пехота: оборона +1,0, здоровье +5%",
        "position": (4, 9),
        "unit_bonuses": {"infantry": {"defense": 1.0, "health": 0.05}},
    },
    {
        "id": "army_armor_gunnery", "name": "Танковая огневая подготовка",
        "short": "Танковая атака", "cost": 2000, "points": 48,
        "requires": ("army_infantry_protection",),
        "effect": "Танки: атака +1,8, здоровье +5%",
        "position": (4, 10),
        "unit_bonuses": {"armor": {"attack": 1.8, "health": 0.05}},
    },
    {
        "id": "army_armor_protection", "name": "Усиленное бронирование",
        "short": "Бронирование", "cost": 2350, "points": 56,
        "requires": ("army_armor_gunnery",),
        "effect": "Танки: оборона +1,0, здоровье +10%",
        "position": (4, 11),
        "unit_bonuses": {"armor": {"defense": 1.0, "health": 0.10}},
    },
    {
        "id": "army_field_hospitals", "name": "Полевые госпитали",
        "short": "Полевые госпитали", "cost": 2550, "points": 61,
        "requires": ("army_armor_protection",),
        "effect": "Восстановление здоровья дивизий быстрее на 50%",
        "position": (4, 12),
        "bonuses": {"division_recovery": 0.50},
    },
    {
        "id": "naval_logistics", "name": "Морская логистика",
        "short": "Морская логистика", "cost": 420, "points": 10,
        "requires": (NATIONAL_FOUNDATION_ID,),
        "effect": "Строительство кораблей дешевле на 5%",
        "position": (5, 1), "national_branch_root": True,
        "bonuses": {"ship_cost": -0.05},
    },
    {
        "id": "naval_transport", "name": "Транспортный флот",
        "short": "Транспортный флот", "cost": 1100, "points": 28,
        "requires": ("naval_logistics",),
        "effect": "Открывает строительство транспортных кораблей",
        "position": (5, 2),
    },
    {
        "id": "naval_landing_craft", "name": "Десантные корабли",
        "short": "Десантный флот", "cost": 1750, "points": 42,
        "requires": ("naval_transport",),
        "effect": "Открывает корабли увеличенной вместимости",
        "position": (5, 3),
    },
    {
        "id": "naval_convoys", "name": "Система морских конвоев",
        "short": "Морские конвои", "cost": 1450, "points": 34,
        "requires": ("naval_logistics",),
        "effect": "Вместимость кораблей +1, корабли дешевле на 5%",
        "position": (5, 4),
        "bonuses": {"ship_capacity": 1, "ship_cost": -0.05},
    },
    {
        "id": "naval_fleet_command", "name": "Объединённое командование флота",
        "short": "Командование флота", "cost": 2050, "points": 48,
        "requires": ("naval_convoys", "naval_landing_craft"),
        "effect": "Корабли проходят на одну морскую клетку больше за день",
        "position": (5, 5), "bonuses": {"ship_speed": 1},
    },
    {
        "id": "naval_maritime_supply", "name": "Морские линии снабжения",
        "short": "Морское снабжение", "cost": 2500, "points": 59,
        "requires": ("naval_fleet_command",),
        "effect": "Выпуск снабжения +10%, вместимость кораблей +1",
        "position": (5, 6),
        "bonuses": {"supply_output": 0.10, "ship_capacity": 1},
    },
    {
        "id": "revolution_attempts", "name": "Революционные попытки",
        "short": "Революционные попытки", "cost": 500, "points": 12,
        "requires": (NATIONAL_FOUNDATION_ID,),
        "effect": "Открывает выбор: поддержать революцию или укрепить государство",
        "position": (6, 1), "national_branch_root": True,
    },
    {
        "id": "revolutionary_movement", "name": "Революционное движение",
        "short": "Поддержка восстания", "cost": 1200, "points": 28,
        "political_power_cost": 25,
        "requires": ("revolution_attempts",),
        "choice_group": "revolution_strategy",
        "effect": "Поддержка восстания +10%, повстанцы захватывают ещё 1 регион",
        "position": (6, 2),
        "bonuses": {"rebel_support": 0.10, "rebel_territories": 1},
    },
    {
        "id": "counterrevolution", "name": "Контрреволюционная политика",
        "short": "Защита государства", "cost": 1700, "points": 40,
        "political_power_cost": 45,
        "requires": ("revolution_attempts",),
        "choice_group": "revolution_strategy",
        "effect": "Сдерживание восстаний +12%; ветка требует большие средства и политическую власть",
        "position": (7, 2),
        "bonuses": {"rebel_suppression": 0.12},
    },
    {
        "id": "revolutionary_cells", "name": "Подпольные ячейки",
        "short": "Подпольные ячейки", "cost": 1700, "points": 40,
        "political_power_cost": 30,
        "requires": ("revolutionary_movement",),
        "effect": "Сила повстанцев +15%, ещё 1 регион при революции",
        "position": (6, 3),
        "bonuses": {"rebel_strength": 0.15, "rebel_territories": 1},
    },
    {
        "id": "revolutionary_front", "name": "Народный революционный фронт",
        "short": "Народный фронт", "cost": 2300, "points": 54,
        "political_power_cost": 35,
        "requires": ("revolutionary_cells",),
        "effect": "Сила повстанцев +20%, поддержка +10%, недовольство +0,01",
        "position": (6, 4),
        "bonuses": {
            "rebel_strength": 0.20, "rebel_support": 0.10, "unrest": 0.01,
        },
    },
    {
        "id": "revolutionary_network", "name": "Общенациональная сеть сопротивления",
        "short": "Сеть сопротивления", "cost": 2900, "points": 68,
        "political_power_cost": 40,
        "requires": ("revolutionary_front",),
        "effect": "Повстанцы получают ещё 1 регион и силу +15%",
        "position": (6, 5),
        "bonuses": {"rebel_territories": 1, "rebel_strength": 0.15},
    },
    {
        "id": "counterintelligence", "name": "Контрразведка",
        "short": "Контрразведка", "cost": 2000, "points": 47,
        "political_power_cost": 50,
        "requires": ("counterrevolution",),
        "effect": "Сдерживание восстаний +18%; демократия ослабляет этот эффект на 75%",
        "position": (7, 3),
        "bonuses": {"rebel_suppression": 0.18},
    },
    {
        "id": "national_guard", "name": "Национальная гвардия",
        "short": "Национальная гвардия", "cost": 2700, "points": 63,
        "political_power_cost": 65,
        "requires": ("counterintelligence",),
        "effect": "Сдерживание восстаний +25%, содержание армии +5%",
        "position": (7, 4),
        "bonuses": {"rebel_suppression": 0.25, "upkeep": 0.05},
    },
    {
        "id": "anti_rebellion_network", "name": "Сеть защиты государства",
        "short": "Защита государства", "cost": 3400, "points": 80,
        "political_power_cost": 80,
        "requires": ("national_guard",),
        "effect": "Сдерживание восстаний +25%, стабильность +0,01; демократия ослабляет сдерживание на 75%",
        "position": (7, 5),
        "bonuses": {"rebel_suppression": 0.25, "stability": 0.01},
    },
)

WW2_ARMOR_MODELS = {
    "germany": ("Panzer III", "Tiger I", "Panther", "Tiger II"),
    "ussr": ("BT-7", "T-34", "T-34-85", "IS-2"),
    "usa": ("M3 Lee", "M4 Sherman", "M4A3E8 Sherman", "M26 Pershing"),
    "uk": ("Cruiser Mk IV", "Churchill", "Cromwell", "Comet"),
    "japan": ("Type 95 Ha-Go", "Type 97 Chi-Ha", "Type 3 Chi-Nu", "Type 4 Chi-To"),
    "france": ("Char D2", "Somua S35", "Char B1 bis", "FCM F1"),
    "italy": ("L3/35", "M13/40", "P26/40", "P43"),
    "poland": ("7TP", "10TP", "14TP", "20TP"),
    "china": ("Vickers 6-ton", "T-26", "M3 Stuart", "M4 Sherman"),
    "czechoslovakia": ("LT vz. 35", "LT vz. 38", "Škoda T-21", "Škoda T-25"),
    "yugoslavia": ("R-35", "LT vz. 35", "M3 Stuart", "M4 Sherman"),
}
WW2_INFANTRY_MODELS = {
    "germany": ("Kar98k и MG 34", "StG 44"),
    "ussr": ("Мосин—Наган и ППШ-41", "СВТ-40"),
    "usa": ("M1 Garand и BAR", "M1 Carbine"),
    "uk": ("Lee-Enfield и Bren", "Sten"),
    "japan": ("Arisaka Type 99", "Type 100"),
    "france": ("MAS-36 и FM 24/29", "MAS-38"),
    "italy": ("Carcano и Breda 30", "MAB 38"),
    "poland": ("Wz. 29 и BAR", "Błyskawica"),
    "china": ("Hanyang 88 и ZB vz. 26", "Type 24"),
    "czechoslovakia": ("vz. 24 и ZB vz. 26", "ZK-383"),
    "yugoslavia": ("M24 и M37", "M24 и ZB vz. 26"),
}

WW2_NATIONAL_TECH_PACKS = {
    "germany": (
        (
            ("Четырёхлетний план", "Производство +8%", {"production": 0.08}),
            ("Синтетическое топливо", "Содержание армии −4%, производство +4%",
             {"upkeep": -0.04, "production": 0.04}),
            ("Централизация военного выпуска", "Военная сила +7%, производство +4%",
             {"military": 0.07, "production": 0.04}),
        ),
        (
            ("Миссия-командование", "Военная сила +5%, готовность +2%",
             {"military": 0.05, "readiness": 0.02}),
            ("Блицкриг", "Военная сила +8%, готовность +3%",
             {"military": 0.08, "readiness": 0.03}),
            ("Панцерваффе", "Танковая атака +0,8, оборона +0,2",
             {}, {"armor": {"attack": 0.8, "defense": 0.2}}),
        ),
    ),
    "ussr": (
        (
            ("Вторая пятилетка", "Производство +8%", {"production": 0.08}),
            ("Эвакуация заводов", "Производство +6%, устойчивость +2%",
             {"production": 0.06, "stability": 0.02}),
            ("Уральский промышленный пояс", "Производство +8%, военная сила +4%",
             {"production": 0.08, "military": 0.04}),
        ),
        (
            ("Глубокая операция", "Военная сила +6%, готовность +2%",
             {"military": 0.06, "readiness": 0.02}),
            ("Гвардейские части", "Военная сила +7%, поддержка +2%",
             {"military": 0.07, "war_support": 0.02}),
            ("Реактивная артиллерия", "Пехотная атака +0,8, оборона +0,2",
             {}, {"infantry": {"attack": 0.8, "defense": 0.2}}),
        ),
    ),
    "uk": (
        (
            ("Радарная сеть Chain Home", "Исследования +8%, оборона +3%",
             {"research": 0.08, "military": 0.03}),
            ("Атлантические конвои", "Производство +5%, содержание −3%",
             {"production": 0.05, "upkeep": -0.03}),
            ("Военный кабинет", "Политическая сила +6%, поддержка +2%",
             {"political_power": 0.06, "support": 0.02}),
        ),
        (
            ("Интеграция RAF", "Военная сила +5%, готовность +2%",
             {"military": 0.05, "readiness": 0.02}),
            ("Имперская логистика", "Производство +5%, содержание −4%",
             {"production": 0.05, "upkeep": -0.04}),
            ("Бронетанковая школа", "Танковая оборона +0,8, атака +0,3",
             {}, {"armor": {"attack": 0.3, "defense": 0.8}}),
        ),
    ),
    "france": (
        (
            ("Национальный арсенал", "Производство +7%", {"production": 0.07}),
            ("Программа перевооружения", "Военная сила +5%, производство +4%",
             {"military": 0.05, "production": 0.04}),
            ("Военная промышленность", "Производство +7%, содержание −2%",
             {"production": 0.07, "upkeep": -0.02}),
        ),
        (
            ("Оборона по рубежам", "Военная сила +5%, стабильность +2%",
             {"military": 0.05, "stability": 0.02}),
            ("Маневренная доктрина", "Готовность +4%, военная сила +4%",
             {"readiness": 0.04, "military": 0.04}),
            ("Тяжёлые танковые части", "Танковая оборона +0,9, атака +0,4",
             {}, {"armor": {"attack": 0.4, "defense": 0.9}}),
        ),
    ),
    "italy": (
        (
            ("Политика автаркии", "Производство +7%, доход −2%",
             {"production": 0.07, "taxes": -0.02}),
            ("Ливийская инфраструктура", "Развитие +5%, содержание −3%",
             {"development": 5, "upkeep": -0.03}),
            ("Программа вооружений", "Военная сила +6%, производство +4%",
             {"military": 0.06, "production": 0.04}),
        ),
        (
            ("Regia Marina", "Военная сила +5%, готовность +2%",
             {"military": 0.05, "readiness": 0.02}),
            ("Североафриканское снабжение", "Содержание −5%, производство +3%",
             {"upkeep": -0.05, "production": 0.03}),
            ("Смешанные бронетанковые части", "Танковая атака +0,6, оборона +0,4",
             {}, {"armor": {"attack": 0.6, "defense": 0.4}}),
        ),
    ),
    "poland": (
        (
            ("Центральный промышленный округ", "Производство +7%",
             {"production": 0.07}),
            ("Бюро шифров", "Исследования +8%, политическая сила +3%",
             {"research": 0.08, "political_power": 0.03}),
            ("Мобилизация заводов", "Производство +5%, готовность +3%",
             {"production": 0.05, "readiness": 0.03}),
        ),
        (
            ("План модернизации армии", "Военная сила +5%, готовность +2%",
             {"military": 0.05, "readiness": 0.02}),
            ("Оборона рубежей", "Военная сила +6%, стабильность +2%",
             {"military": 0.06, "stability": 0.02}),
            ("Мобильные бригады", "Пехотная атака +0,5, оборона +0,5",
             {}, {"infantry": {"attack": 0.5, "defense": 0.5}}),
        ),
    ),
    "japan": (
        (
            ("Мобилизация дзайбацу", "Производство +7%",
             {"production": 0.07}),
            ("Имперские ресурсные зоны", "Производство +5%, содержание −3%",
             {"production": 0.05, "upkeep": -0.03}),
            ("Авиастроительные концерны", "Исследования +5%, военная сила +4%",
             {"research": 0.05, "military": 0.04}),
        ),
        (
            ("Кидо Бутай", "Военная сила +6%, готовность +2%",
             {"military": 0.06, "readiness": 0.02}),
            ("Морская авиация", "Военная сила +5%, исследования +4%",
             {"military": 0.05, "research": 0.04}),
            ("Сухопутные силы империи", "Пехотная атака +0,7, оборона +0,3",
             {}, {"infantry": {"attack": 0.7, "defense": 0.3}}),
        ),
    ),
    "usa": (
        (
            ("Арсенал демократии", "Производство +10%",
             {"production": 0.10}),
            ("Ленд-лиз", "Производство +5%, поддержка +2%",
             {"production": 0.05, "support": 0.02}),
            ("Манхэттенский проект", "Исследования +12%",
             {"research": 0.12}),
        ),
        (
            ("Общевойсковая координация", "Военная сила +5%, готовность +2%",
             {"military": 0.05, "readiness": 0.02}),
            ("Стратегическая авиация", "Военная сила +6%, производство +3%",
             {"military": 0.06, "production": 0.03}),
            ("Моторизованная армия", "Танковая атака +0,6, оборона +0,5",
             {}, {"armor": {"attack": 0.6, "defense": 0.5}}),
        ),
    ),
    "china": (
        (
            ("Военные арсеналы Китая", "Производство +6%",
             {"production": 0.06}),
            ("Единый фронт", "Поддержка +4%, стабильность +2%",
             {"support": 0.04, "stability": 0.02}),
            ("Мобильные мастерские", "Производство +5%, содержание −3%",
             {"production": 0.05, "upkeep": -0.03}),
        ),
        (
            ("Народная война", "Военная сила +6%, готовность +3%",
             {"military": 0.06, "readiness": 0.03}),
            ("Сопротивление в тылу", "Военная сила +5%, поддержка +2%",
             {"military": 0.05, "war_support": 0.02}),
            ("Подготовка союзников", "Пехотная атака +0,5, оборона +0,7",
             {}, {"infantry": {"attack": 0.5, "defense": 0.7}}),
        ),
    ),
    "czechoslovakia": (
        (
            ("Заводы Škoda", "Производство +8%", {"production": 0.08}),
            ("Оборонный экспорт", "Производство +5%, доход +3%",
             {"production": 0.05, "taxes": 0.03}),
            ("Национальный арсенал", "Военная сила +5%, производство +4%",
             {"military": 0.05, "production": 0.04}),
        ),
        (
            ("Пограничные укрепления", "Военная сила +6%, стабильность +2%",
             {"military": 0.06, "stability": 0.02}),
            ("Мобильная оборона", "Готовность +3%, военная сила +4%",
             {"readiness": 0.03, "military": 0.04}),
            ("Чешские бронечасти", "Танковая атака +0,5, оборона +0,7",
             {}, {"armor": {"attack": 0.5, "defense": 0.7}}),
        ),
    ),
    "yugoslavia": (
        (
            ("Балканские арсеналы", "Производство +6%", {"production": 0.06}),
            ("Местные оружейные мастерские", "Производство +5%, содержание −3%",
             {"production": 0.05, "upkeep": -0.03}),
            ("Союзные поставки", "Производство +4%, готовность +3%",
             {"production": 0.04, "readiness": 0.03}),
        ),
        (
            ("Горная оборона", "Военная сила +6%, оборона пехоты +0,5",
             {"military": 0.06}, {"infantry": {"defense": 0.5}}),
            ("Партизанская сеть", "Военная сила +5%, поддержка +3%",
             {"military": 0.05, "support": 0.03}),
            ("Народная армия", "Пехотная атака +0,6, оборона +0,6",
             {}, {"infantry": {"attack": 0.6, "defense": 0.6}}),
        ),
    ),
}


def _build_ww2_national_tech_nodes(country_id):
    prefix = f"ww2_{country_id}"
    nodes = []
    for column, branch_name, branch, foundation_id in (
        (
            1, "industry", WW2_NATIONAL_TECH_PACKS[country_id][0],
            "factory_standardization",
        ),
        (
            4, "doctrine", WW2_NATIONAL_TECH_PACKS[country_id][1],
            "army_professionalization",
        ),
    ):
        previous_id = f"{prefix}__core__{foundation_id}"
        row = max(
            node["position"][1]
            for node in TECH_TREE
            if node["position"][0] == column
        ) + 1
        for index, entry in enumerate(branch):
            name, effect, bonuses = entry[:3]
            unit_bonuses = entry[3] if len(entry) > 3 else {}
            technology_id = f"{prefix}_{branch_name}_{index + 1}"
            nodes.append({
                "id": technology_id,
                "name": name,
                "short": name,
                "cost": 900 + index * 350,
                "points": 24 + index * 9,
                "requires": (previous_id,),
                "effect": effect,
                "position": (column, row + index),
                "bonuses": bonuses,
                "unit_bonuses": unit_bonuses,
            })
            previous_id = technology_id
    return tuple(nodes)


WW2_NATIONAL_TECH_NODES_BY_COUNTRY = {
    country_id: _build_ww2_national_tech_nodes(country_id)
    for country_id in WW2_NATIONAL_TECH_PACKS
}
WW2_NATIONAL_TECH_NODES = tuple(
    node
    for country_nodes in WW2_NATIONAL_TECH_NODES_BY_COUNTRY.values()
    for node in country_nodes
)

WW2_TECH_PROFILES = {
    "germany": {
        "production": 1.08, "military": 1.20, "research": 0.95,
        "taxes": 0.92, "stability": 0.90, "support": 0.90,
        "readiness": 1.15, "upkeep": 1.12,
    },
    "ussr": {
        "production": 1.15, "military": 1.14, "research": 0.95,
        "taxes": 0.90, "stability": 0.95, "support": 1.08,
        "readiness": 1.10, "upkeep": 1.08,
    },
    "uk": {
        "production": 1.00, "military": 0.98, "research": 1.16,
        "taxes": 1.08, "stability": 1.12, "support": 1.10,
        "readiness": 1.04, "upkeep": 0.94,
    },
    "france": {
        "production": 0.98, "military": 1.02, "research": 1.04,
        "taxes": 1.00, "stability": 1.12, "support": 1.08,
        "readiness": 1.00, "upkeep": 1.00,
    },
    "italy": {
        "production": 0.94, "military": 0.96, "research": 0.94,
        "taxes": 0.96, "stability": 0.94, "support": 0.96,
        "readiness": 0.98, "upkeep": 1.10,
    },
    "poland": {
        "production": 0.90, "military": 1.10, "research": 0.96,
        "taxes": 0.92, "stability": 1.02, "support": 1.04,
        "readiness": 1.12, "upkeep": 1.04,
    },
    "japan": {
        "production": 1.06, "military": 1.17, "research": 0.98,
        "taxes": 0.95, "stability": 0.93, "support": 1.00,
        "readiness": 1.12, "upkeep": 1.08,
    },
    "usa": {
        "production": 1.25, "military": 1.02, "research": 1.17,
        "taxes": 1.08, "stability": 1.05, "support": 1.08,
        "readiness": 1.00, "upkeep": 0.92,
    },
    "china": {
        "production": 0.82, "military": 1.06, "research": 0.85,
        "taxes": 0.85, "stability": 0.82, "support": 1.18,
        "readiness": 1.10, "upkeep": 1.12,
    },
    "czechoslovakia": {
        "production": 1.15, "military": 1.04, "research": 1.05,
        "taxes": 1.02, "stability": 1.04, "support": 1.00,
        "readiness": 1.02, "upkeep": 0.98,
    },
    "yugoslavia": {
        "production": 0.90, "military": 1.12, "research": 0.92,
        "taxes": 0.90, "stability": 0.98, "support": 1.12,
        "readiness": 1.10, "upkeep": 1.08,
    },
}
_TECH_TREE_BY_ID = {node["id"]: node for node in TECH_TREE}
WW2_TECH_BONUS_NAMES = {
    "production": "производство",
    "research": "исследования",
    "taxes": "налоги",
    "military": "военная сила",
    "stability": "стабильность",
    "support": "поддержка правительства",
    "political_power": "политическая сила",
    "readiness": "готовность армии",
    "war_support": "поддержка войны",
    "upkeep": "содержание",
    "unrest": "недовольство",
    "population_growth": "рост населения",
    "factory_output": "эффективность заводов",
    "construction_speed": "скорость строительства",
    "building_cost": "стоимость построек",
    "factory_capacity": "лимит заводов",
    "economic_stability": "экономическая устойчивость",
    "food_balance": "продовольственный баланс",
    "daily_income": "ежедневный доход",
    "division_attack": "атака дивизий",
    "division_defense": "оборона дивизий",
    "division_health": "здоровье дивизий",
    "division_recovery": "восстановление здоровья",
    "division_training_speed": "скорость подготовки дивизий",
    "movement_speed": "скорость движения дивизий",
    "supply_use": "расход снабжения",
    "supply_output": "производство снабжения",
    "winter_resistance": "сопротивление зиме",
    "ship_cost": "стоимость кораблей",
    "ship_capacity": "вместимость кораблей",
    "ship_speed": "скорость кораблей",
    "war_deterrence": "сдерживание нападения",
    "rebel_support": "поддержка восстаний",
    "rebel_strength": "сила повстанцев",
    "rebel_territories": "территории восстания",
    "rebel_suppression": "подавление восстаний",
}
WW2_TECH_IMMEDIATE_NAMES = {
    "industry": "промышленность",
    "development": "развитие",
    "farms": "фермы",
    "food": "продовольствие",
    "power_plants": "электростанции",
    "energy": "энергия",
    "stability": "стабильность",
    "government_support": "поддержка правительства",
    "research_points": "очки исследований",
    "army_readiness": "готовность армии",
    "money": "казна",
}


def _ww2_technology_profile(country_id):
    profile = WW2_TECH_PROFILES.get(country_id)
    if profile:
        return profile
    seed = sum((index + 1) * ord(char) for index, char in enumerate(country_id))
    return {
        "production": 0.86 + seed % 8 * 0.04,
        "military": 0.90 + seed % 7 * 0.035,
        "research": 0.88 + seed % 6 * 0.045,
        "taxes": 0.88 + seed % 7 * 0.04,
        "stability": 0.90 + seed % 5 * 0.04,
        "support": 0.90 + seed % 6 * 0.04,
        "readiness": 0.92 + seed % 5 * 0.04,
        "upkeep": 0.92 + seed % 7 * 0.035,
    }


def _ww2_core_bonus_map(country_id, source_node):
    bonuses = dict(source_node.get("bonuses", {}))
    profile = _ww2_technology_profile(country_id)
    return {
        key: value * profile.get(key, 1.0)
        for key, value in bonuses.items()
    }


def _ww2_core_effect_text(bonuses, immediate):
    count_bonuses = {
        "factory_capacity", "ship_capacity", "ship_speed",
        "rebel_territories",
    }
    effects = []
    for key, value in bonuses.items():
        label = WW2_TECH_BONUS_NAMES.get(key)
        if not label:
            continue
        formatted_value = (
            f"{value:+g}" if key in count_bonuses
            else f"{value * 100:+g}%"
        )
        effects.append(f"{label} {formatted_value}")
    for key, value in immediate.items():
        label = WW2_TECH_IMMEDIATE_NAMES.get(key)
        if label:
            effects.append(f"{label} {value:+g}")
    return ", ".join(effects) or "Технология открывает национальную модернизацию"


def ww2_core_technology_id(country_id, source_id):
    return f"ww2_{country_id}__core__{source_id}"


def _build_ww2_national_core_tree(country_id, country_name):
    source_nodes = {
        node["id"]: node for node in TECH_TREE
        if not node.get("national_root")
    }
    technology_ids = {
        source_id: ww2_core_technology_id(country_id, source_id)
        for source_id in source_nodes
    }
    national_nodes = []
    for source in source_nodes.values():
        technology_id = technology_ids[source["id"]]
        bonuses = _ww2_core_bonus_map(country_id, source)
        immediate = dict(source.get("immediate", {}))
        national_nodes.append({
            **source,
            "id": technology_id,
            "name": f"{country_name}: {source['name']}",
            "short": source["short"],
            "requires": tuple(
                (
                    NATIONAL_FOUNDATION_ID
                    if required == NATIONAL_FOUNDATION_ID
                    else technology_ids[required]
                )
                for required in source["requires"]
            ),
            "position": source["position"],
            "choice_group": (
                f"ww2_{country_id}_{source['choice_group']}"
                if source.get("choice_group") else None
            ),
            "bonuses": bonuses,
            "immediate": immediate,
            "effect": _ww2_core_effect_text(bonuses, immediate),
        })
    return tuple(national_nodes)


def national_ww2_technology_tree(country_id, country_name):
    armor_models = WW2_ARMOR_MODELS.get(
        country_id,
        tuple(f"{country_name} Mk.{number}" for number in ("I", "II", "III", "IV")),
    )
    infantry_models = WW2_INFANTRY_MODELS.get(
        country_id,
        (f"{country_name} пехотное вооружение I", f"{country_name} пехотное вооружение II"),
    )
    prefix = f"ww2_{country_id}"
    military_nodes = [
        {
            "id": f"{prefix}_infantry_1",
            "name": f"Пехотное вооружение: {infantry_models[0]}",
            "short": "Стрелковое оружие",
            "cost": 450,
            "points": 12,
            "requires": (ww2_core_technology_id(
                country_id, "army_professionalization"
            ),),
            "effect": "Пехота: атака +0,6, оборона +0,8",
            "position": (4, 0),
            "unit_models": {"infantry": infantry_models[0]},
            "unit_bonuses": {"infantry": {"attack": 0.6, "defense": 0.8}},
        },
        {
            "id": f"{prefix}_infantry_2",
            "name": f"Пехотное вооружение: {infantry_models[1]}",
            "short": "Пехотная модернизация",
            "cost": 900,
            "points": 24,
            "requires": (f"{prefix}_infantry_1",),
            "effect": "Пехота: атака +0,9, оборона +0,6",
            "position": (4, 0),
            "unit_models": {"infantry": infantry_models[1]},
            "unit_bonuses": {"infantry": {"attack": 0.9, "defense": 0.6}},
        },
        {
            "id": f"{prefix}_artillery_1",
            "name": f"Артиллерийская школа {country_name}",
            "short": "Артиллерия",
            "cost": 700,
            "points": 18,
            "requires": (f"{prefix}_infantry_1",),
            "effect": "Пехота: атака +0,7; оборона +0,3",
            "position": (4, 0),
            "unit_bonuses": {"infantry": {"attack": 0.7, "defense": 0.3}},
        },
    ]
    for index, model in enumerate(armor_models):
        requirement = (
            (f"{prefix}_infantry_1",)
            if index == 0
            else (f"{prefix}_armor_{index}",)
        )
        military_nodes.append({
            "id": f"{prefix}_armor_{index + 1}",
            "name": f"Бронетехника: {model}",
            "short": model,
            "cost": 800 + index * 350,
            "points": 22 + index * 9,
            "requires": requirement,
            "effect": (
                "Открывает танковые дивизии; танки: атака +1,2, оборона +0,5"
                if index == 0
                else f"Танки: атака +1,1, оборона +0,4; модель {model}"
            ),
            "position": (4, 0),
            "unlock_unit": "armor" if index == 0 else None,
            "unit_models": {"armor": model},
            "unit_bonuses": {
                "armor": {"attack": 1.2 if index == 0 else 1.1, "defense": 0.5 if index == 0 else 0.4}
            },
        })
    core_nodes = _build_ww2_national_core_tree(country_id, country_name)
    root = dict(next(
        node for node in TECH_TREE
        if node.get("national_root")
    ))
    root["name"] = f"{country_name}: Развитие государства"

    country_nodes = [
        dict(node)
        for node in WW2_NATIONAL_TECH_NODES_BY_COUNTRY.get(country_id, ())
    ]
    factory_rows = [
        node["position"][1] for node in core_nodes
        if node["position"][0] == 1
    ]
    army_rows = [
        node["position"][1] for node in core_nodes
        if node["position"][0] == 4
    ]
    factory_row = max(factory_rows, default=0) + 1
    for node in country_nodes:
        if "_industry_" in node["id"]:
            node["position"] = (1, factory_row)
            factory_row += 1
        else:
            node["position"] = (4, max(army_rows, default=0) + 1)
            army_rows.append(node["position"][1])
        if node["requires"] == (f"{prefix}_infantry_1",):
            source_id = (
                "factory_standardization"
                if "_industry_" in node["id"]
                else "army_professionalization"
            )
            node["requires"] = (ww2_core_technology_id(country_id, source_id),)

    army_row = max(army_rows, default=0) + 1
    for node in military_nodes:
        if node["id"].endswith("_infantry_1"):
            node["position"] = (4, army_row)
        elif node["id"].endswith("_infantry_2"):
            node["position"] = (4, army_row + 1)
        elif node["id"].endswith("_artillery_1"):
            node["position"] = (4, army_row + 2)
        else:
            armor_index = int(node["id"].rsplit("_", 1)[1])
            node["position"] = (4, army_row + 2 + armor_index)

    prefix = f"ww2_{country_id}_naval"
    naval_row = max(
        (
            node["position"][1] for node in core_nodes
            if node["position"][0] == 5
        ),
        default=0,
    ) + 1
    naval_nodes = (
        {
            "id": f"{prefix}_transport",
            "name": f"Морская логистика {country_name}",
            "short": "Транспортный флот",
            "cost": 1100,
            "points": 28,
            "requires": (ww2_core_technology_id(
                country_id, "naval_logistics"
            ),),
            "effect": "Открывает строительство транспортных кораблей",
            "position": (5, naval_row),
        },
        {
            "id": f"{prefix}_landing_craft",
            "name": f"Десантные корабли {country_name}",
            "short": "Десантный флот",
            "cost": 1750,
            "points": 42,
            "requires": (f"{prefix}_transport",),
            "effect": "Открывает корабли увеличенной вместимости",
            "position": (5, naval_row + 1),
        },
    )
    root["position"] = (3, 0)
    return (root, *core_nodes, *country_nodes, *military_nodes, *naval_nodes)


def national_foundation_tree(technology_tree):
    if any(node.get("national_root") for node in technology_tree):
        return tuple(technology_tree)

    branch_roots = {}
    for node in technology_tree:
        if node["requires"]:
            continue
        column, row = node["position"]
        current = branch_roots.get(column)
        if current is None or row < current["position"][1]:
            branch_roots[column] = node

    root_source = next(
        (node for node in TECH_TREE if node["id"] == NATIONAL_FOUNDATION_ID),
        None,
    )
    root = dict(root_source) if root_source else {
        "id": NATIONAL_FOUNDATION_ID,
        "name": "Развитие государства",
        "short": "Развитие",
        "cost": 320,
        "points": 8,
        "requires": (),
        "effect": "Открывает направления развития страны",
        "position": (0, 0),
        "national_root": True,
    }
    roots_by_id = {
        node["id"]: column for column, node in branch_roots.items()
    }
    nodes = []
    for node in technology_tree:
        updated = dict(node)
        column, row = node["position"]
        updated["position"] = (column, row + 2)
        if not node["requires"]:
            if roots_by_id.get(node["id"]) == column:
                updated["requires"] = (NATIONAL_FOUNDATION_ID,)
                updated["national_branch_root"] = True
            elif column in branch_roots:
                updated["requires"] = (branch_roots[column]["id"],)
            else:
                updated["requires"] = (NATIONAL_FOUNDATION_ID,)
        nodes.append(updated)
    return (root, *nodes)


def division_technology_bonuses(techs, unit_type, technology_tree):
    bonuses = {"attack": 0.0, "defense": 0.0, "health": 0.0}
    for node in technology_tree:
        if node["id"] not in techs:
            continue
        for stat, value in node.get("unit_bonuses", {}).get(unit_type, {}).items():
            bonuses[stat] = bonuses.get(stat, 0.0) + value
    return bonuses


def technology_bonuses(techs):
    return dict(_cached_technology_bonus_items(frozenset(techs)))


@lru_cache(maxsize=256)
def _cached_technology_bonus_items(techs):
    bonuses = {}
    for node in (
        TECH_TREE + SURVIVOR_TECH_TREE + ZOMBIE_TECH_TREE
        + WW2_NATIONAL_TECH_NODES
    ):
        if node["id"] not in techs:
            continue
        for key, value in node.get("bonuses", {}).items():
            bonuses[key] = bonuses.get(key, 0) + value
    for technology_id in techs:
        if not technology_id.startswith("ww2_") or "__core__" not in technology_id:
            continue
        country_id, _, source_id = technology_id[4:].partition("__core__")
        source = _TECH_TREE_BY_ID.get(source_id)
        if not source:
            continue
        for key, value in _ww2_core_bonus_map(country_id, source).items():
            bonuses[key] = bonuses.get(key, 0) + value
    return tuple(bonuses.items())


def technology_branch_locked(techs, technology_id, technology_tree=TECH_TREE):
    node = next(
        (item for item in technology_tree if item["id"] == technology_id),
        None,
    )
    if not node or not node.get("choice_group"):
        return False
    return any(
        other["id"] in techs
        and other.get("choice_group") == node["choice_group"]
        and other["id"] != technology_id
        for other in technology_tree
    )


def validate_research(
    country, technology_id, technology_tree=TECH_TREE, paid=False
):
    node = next(
        (item for item in technology_tree if item["id"] == technology_id),
        None,
    )
    if node is None:
        return False, "Технология не найдена"
    if technology_id in country.techs:
        return False, "Технология уже изучена"
    if technology_branch_locked(country.techs, technology_id, technology_tree):
        return False, "Вы уже выбрали другую ветку развития"
    missing = [required for required in node["requires"] if required not in country.techs]
    if missing:
        return False, "Сначала изучите предыдущую технологию"
    if not paid and country.money < node["cost"]:
        return False, f"Нужно денег: {node['cost']}"
    if not paid and country.research_points < node["points"]:
        return False, f"Не хватает очков исследований: {node['points']}"
    political_power_cost = node.get("political_power_cost", 0)
    if not paid and country.political_power < political_power_cost:
        return False, (
            f"Не хватает политической власти: {political_power_cost}"
        )
    return True, node


def _apply_technology_immediate(country, immediate):
    capped_stats = {
        "industry", "development", "stability", "government_support",
        "energy", "food", "army_readiness", "military",
    }
    for stat, change in immediate.items():
        if not hasattr(country, stat):
            raise ValueError(f"Unknown immediate technology effect: {stat}")
        value = getattr(country, stat) + change
        if stat in capped_stats:
            value = max(0, min(100, value))
        setattr(country, stat, value)


def research(country, technology_id, technology_tree=TECH_TREE, paid=False):
    valid, result = validate_research(
        country, technology_id, technology_tree, paid=paid
    )
    if not valid:
        return False, result
    node = result
    if not paid:
        country.money -= node["cost"]
        country.research_points -= node["points"]
        country.political_power -= node.get("political_power_cost", 0)
    country.techs.add(technology_id)
    _apply_technology_immediate(country, node.get("immediate", {}))
    return True, f"Исследование завершено: {node['name']}"
