POLITICAL_COURSES = (
    {
        "id": "national_reconstruction",
        "name": "Национальное восстановление",
        "description": "Единая программа восстановления институтов и инфраструктуры.",
        "cost": 700,
        "political_power": 120,
        "days": 25,
        "requires": (),
        "position": (1, 0),
        "bonuses": {"production": 0.04, "stability": 0.01},
        "immediate": {"stability": 3, "unrest": -2},
    },
    {
        "id": "industrial_mobilization",
        "name": "Индустриальный рывок",
        "description": "Ускоряет промышленный выпуск ценой части налоговых поступлений.",
        "cost": 950,
        "political_power": 160,
        "days": 35,
        "requires": ("national_reconstruction",),
        "choice_group": "national_model",
        "position": (0, 1),
        "bonuses": {"production": 0.10, "taxes": -0.03, "military": 0.04},
        "immediate": {"industry": 6},
    },
    {
        "id": "social_contract",
        "name": "Общественный договор",
        "description": "Повышает поддержку и снижает недовольство за счёт бюджета.",
        "cost": 1000,
        "political_power": 170,
        "days": 40,
        "requires": ("national_reconstruction",),
        "choice_group": "national_model",
        "position": (1, 1),
        "bonuses": {"stability": 0.025, "support": 0.025, "taxes": -0.08, "unrest": -0.02},
        "immediate": {"government_support": 5, "unrest": -4},
    },
    {
        "id": "fiscal_reform",
        "name": "Финансовая либерализация",
        "description": "Увеличивает доходы и исследования, но повышает внутреннее напряжение.",
        "cost": 900,
        "political_power": 180,
        "days": 32,
        "requires": ("national_reconstruction",),
        "choice_group": "national_model",
        "position": (2, 1),
        "bonuses": {"taxes": 0.14, "research": 0.08, "stability": -0.02, "unrest": 0.02},
        "immediate": {"development": 2},
    },
    {
        "id": "leadership_mandate",
        "name": "Новый политический мандат",
        "description": "Сменяет руководство государства и укрепляет общественную легитимность.",
        "cost": 850,
        "political_power": 140,
        "days": 30,
        "requires": ("national_reconstruction",),
        "position": (3, 1),
        "bonuses": {"support": 0.015, "stability": 0.01, "political_power": 0.04},
        "immediate": {"government_support": 6, "stability": 4},
        "change_leader": True,
    },
    {
        "id": "strategic_industry",
        "name": "Стратегическая промышленность",
        "description": "Создаёт резерв для армии и повышает выпуск, увеличивая содержание.",
        "cost": 1350,
        "political_power": 210,
        "days": 45,
        "requires": ("industrial_mobilization",),
        "position": (0, 2),
        "bonuses": {"military": 0.10, "production": 0.10, "upkeep": 0.08, "unrest": 0.01},
        "immediate": {"industry": 8, "army_readiness": 5},
    },
    {
        "id": "universal_welfare",
        "name": "Всеобщие общественные службы",
        "description": "Укрепляет стабильность, поддержку и устойчивость населения.",
        "cost": 1250,
        "political_power": 220,
        "days": 45,
        "requires": ("social_contract",),
        "position": (1, 2),
        "bonuses": {"stability": 0.03, "support": 0.03, "unrest": -0.03, "taxes": -0.06},
        "immediate": {"government_support": 7, "stability": 5},
    },
    {
        "id": "export_economy",
        "name": "Экспортная экономика",
        "description": "Расширяет налоговую базу, повышая нагрузку на общество.",
        "cost": 1300,
        "political_power": 230,
        "days": 42,
        "requires": ("fiscal_reform",),
        "position": (2, 2),
        "bonuses": {"taxes": 0.16, "production": 0.08, "unrest": 0.025},
        "immediate": {"development": 4},
    },
    {
        "id": "molotov_ribbentrop_pact",
        "name": "Пакт о ненападении с Германией",
        "description": "Секретное соглашение: временное ненападение и улучшение отношений.",
        "cost": 1600,
        "political_power": 250,
        "days": 60,
        "requires": ("collective_security",),
        "position": (4, 7),
        "scenario": "ww2",
        "country": "ussr",
        "partner": "germany",
        "min_year": 1939,
        "bonuses": {"political_power": 0.05},
        "immediate": {},
        "pact_days": 365,
        "pact_type": "non_aggression",
        "partner_bonuses": {"political_power": 0.04},
        "relation_change": 30,
    },
    {
        "id": "steel_pact",
        "name": "Стальной пакт",
        "description": "Союз Германии и Италии: общая оборона и координация промышленности.",
        "cost": 1450,
        "political_power": 230,
        "days": 45,
        "requires": ("collective_security",),
        "position": (4, 7),
        "scenario": "ww2",
        "country": "germany",
        "partner": "italy",
        "min_year": 1939,
        "pact_type": "alliance",
        "bonuses": {"military": 0.08, "production": 0.05, "upkeep": 0.04},
        "partner_bonuses": {"military": 0.06, "readiness": 0.04},
        "immediate": {"army_readiness": 5},
        "partner_immediate": {"army_readiness": 4},
        "relation_change": 30,
    },
    {
        "id": "atlantic_charter",
        "name": "Атлантическая хартия",
        "description": "Оборонный союз США и Британии с общей логистикой и научным обменом.",
        "cost": 1800,
        "political_power": 270,
        "days": 50,
        "requires": ("collective_security",),
        "position": (4, 7),
        "scenario": "ww2",
        "country": "usa",
        "partner": "uk",
        "min_year": 1941,
        "pact_type": "alliance",
        "bonuses": {"production": 0.05, "research": 0.08, "military": 0.05},
        "partner_bonuses": {"production": 0.05, "research": 0.06, "readiness": 0.04},
        "immediate": {"army_readiness": 4},
        "partner_immediate": {"army_readiness": 4},
        "relation_change": 35,
    },
    {
        "id": "european_recovery_compact",
        "name": "Европейский пакт восстановления",
        "description": "Торговый договор Франции и Германии: рост выпуска и совместные инвестиции.",
        "cost": 1600,
        "political_power": 240,
        "days": 40,
        "requires": ("economic_missions",),
        "position": (4, 7),
        "scenario": "modern",
        "country": "france",
        "partner": "germany",
        "pact_type": "trade",
        "treaty_days": 730,
        "bonuses": {"taxes": 0.08, "production": 0.06},
        "partner_bonuses": {"taxes": 0.06, "production": 0.05, "research": 0.04},
        "immediate": {"development": 3},
        "partner_immediate": {"development": 2},
        "relation_change": 25,
    },
    {
        "id": "pacific_trade_accord",
        "name": "Тихоокеанское торговое соглашение",
        "description": "США и Япония открывают рынки и обмениваются гражданскими технологиями.",
        "cost": 1750,
        "political_power": 250,
        "days": 40,
        "requires": ("economic_missions",),
        "position": (4, 7),
        "scenario": "modern",
        "country": "usa",
        "partner": "japan",
        "pact_type": "trade",
        "treaty_days": 730,
        "bonuses": {"taxes": 0.07, "research": 0.06},
        "partner_bonuses": {"taxes": 0.07, "production": 0.06},
        "immediate": {"development": 2},
        "partner_immediate": {"development": 2},
        "relation_change": 20,
    },
)


def _additional_focus(
    focus_id, name, description, requires, position, days, cost,
    political_power, bonuses, immediate=None, **conditions,
):
    focus = {
        "id": focus_id,
        "name": name,
        "description": description,
        "cost": cost,
        "political_power": political_power,
        "days": days,
        "requires": requires,
        "position": position,
        "bonuses": bonuses,
        "immediate": immediate or {},
    }
    focus.update(conditions)
    return focus


POLITICAL_COURSES += (
    _additional_focus(
        "industrial_corridors", "Промышленные коридоры",
        "Связывает заводы, сырьевые районы и транспортные узлы.",
        ("strategic_industry",), (0, 3), 38, 1050, 140,
        {"production": 0.07, "taxes": 0.02}, {"development": 4},
    ),
    _additional_focus(
        "engineering_bureau", "Инженерные бюро",
        "Создаёт постоянные группы для модернизации производства.",
        ("industrial_corridors",), (0, 4), 42, 1200, 155,
        {"research": 0.08, "production": 0.04}, {"research_points": 8},
    ),
    _additional_focus(
        "standardized_production", "Стандартизация производства",
        "Упрощает выпуск оборудования и сокращает издержки.",
        ("engineering_bureau",), (0, 5), 46, 1350, 175,
        {"production": 0.12, "upkeep": -0.03}, {"industry": 6},
    ),
    _additional_focus(
        "armaments_network", "Сеть оборонных заводов",
        "Расширяет выпуск вооружений и готовность резервов.",
        ("standardized_production",), (0, 6), 50, 1500, 195,
        {"military": 0.10, "production": 0.08, "upkeep": 0.04},
        {"army_readiness": 5},
    ),
    _additional_focus(
        "industrial_autonomy", "Промышленная самостоятельность",
        "Снижает зависимость от внешних поставок и укрепляет выпуск.",
        ("armaments_network",), (0, 7), 55, 1700, 220,
        {"production": 0.12, "research": 0.05, "unrest": 0.01},
        {"industry": 8},
    ),
    _additional_focus(
        "labor_agreement", "Национальное трудовое соглашение",
        "Сбалансирует интересы работников, предприятий и государства.",
        ("universal_welfare",), (1, 3), 38, 1000, 135,
        {"support": 0.03, "unrest": -0.02, "taxes": -0.03},
        {"government_support": 4},
    ),
    _additional_focus(
        "public_housing", "Программа доступного жилья",
        "Повышает устойчивость общества за счёт государственных вложений.",
        ("labor_agreement",), (1, 4), 42, 1150, 150,
        {"stability": 0.03, "support": 0.035, "production": -0.03},
        {"development": 3},
    ),
    _additional_focus(
        "national_education", "Национальное образование",
        "Расширяет подготовку специалистов и доступ к исследованиям.",
        ("public_housing",), (1, 5), 46, 1300, 170,
        {"research": 0.12, "political_power": 0.03},
        {"research_points": 10},
    ),
    _additional_focus(
        "health_network", "Общенациональная сеть здравоохранения",
        "Снижает социальную напряжённость и укрепляет стабильность.",
        ("national_education",), (1, 6), 50, 1450, 190,
        {"stability": 0.035, "unrest": -0.03},
        {"stability": 4},
    ),
    _additional_focus(
        "social_mobility", "Равные возможности",
        "Поддерживает общественную мобильность и доверие к институтам.",
        ("health_network",), (1, 7), 55, 1650, 215,
        {"support": 0.04, "production": 0.04, "unrest": -0.02},
        {"government_support": 6},
    ),
    _additional_focus(
        "financial_services", "Развитие финансовых услуг",
        "Направляет капитал в производство и долгосрочные проекты.",
        ("export_economy",), (2, 3), 38, 1000, 135,
        {"taxes": 0.10, "research": 0.05},
        {"money": 300},
    ),
    _additional_focus(
        "capital_exchange", "Национальная биржа капитала",
        "Облегчает инвестиции, повышая доход и политическую силу.",
        ("financial_services",), (2, 4), 42, 1150, 150,
        {"taxes": 0.12, "political_power": 0.04},
        {"money": 700},
    ),
    _additional_focus(
        "research_grants", "Фонд прикладных исследований",
        "Финансирует лаборатории и совместные научные проекты.",
        ("capital_exchange",), (2, 5), 46, 1300, 170,
        {"research": 0.12, "taxes": -0.03},
        {"research_points": 12},
    ),
    _additional_focus(
        "export_infrastructure", "Инфраструктура экспорта",
        "Улучшает логистику и доступ предприятий к внешним рынкам.",
        ("research_grants",), (2, 6), 50, 1450, 190,
        {"production": 0.08, "taxes": 0.08},
        {"development": 5},
    ),
    _additional_focus(
        "global_markets", "Глобальные рынки",
        "Укрепляет торговлю и привлекает дополнительные инвестиции.",
        ("export_infrastructure",), (2, 7), 55, 1650, 215,
        {"taxes": 0.14, "production": 0.08, "stability": -0.01},
        {"money": 1100},
    ),
    _additional_focus(
        "civil_service", "Профессиональная государственная служба",
        "Повышает качество управления и скорость работы институтов.",
        ("leadership_mandate",), (3, 2), 36, 900, 120,
        {"stability": 0.02, "political_power": 0.05},
        {"government_support": 3},
    ),
    _additional_focus(
        "state_audit", "Государственный аудит",
        "Сокращает потери бюджета и повышает прозрачность расходов.",
        ("civil_service",), (3, 3), 40, 1050, 140,
        {"taxes": 0.08, "unrest": -0.02},
        {"money": 600},
    ),
    _additional_focus(
        "administrative_reform", "Административная реформа",
        "Упрощает принятие решений и укрепляет государственные службы.",
        ("state_audit",), (3, 4), 44, 1200, 160,
        {"political_power": 0.08, "support": 0.02},
        {"stability": 4},
    ),
    _additional_focus(
        "constitutional_process", "Обновление государственного устройства",
        "Укрепляет институты, сохраняя баланс между властью и обществом.",
        ("administrative_reform",), (3, 5), 48, 1350, 180,
        {"stability": 0.03, "political_power": 0.05, "military": -0.03},
        {"government_support": 4},
    ),
    _additional_focus(
        "national_institutions", "Сильные национальные институты",
        "Развивает независимые службы, образование и долгосрочное планирование.",
        ("constitutional_process",), (3, 6), 52, 1500, 200,
        {"research": 0.05, "stability": 0.03, "support": 0.02},
        {"development": 3},
    ),
    _additional_focus(
        "public_trust", "Общественное доверие",
        "Снижает внутреннее напряжение и повышает поддержку правительства.",
        ("national_institutions",), (3, 7), 56, 1700, 225,
        {"support": 0.04, "unrest": -0.03, "political_power": 0.04},
        {"government_support": 7},
    ),
    _additional_focus(
        "diplomatic_corps", "Корпус внешней службы",
        "Создаёт постоянные дипломатические представительства.",
        ("national_reconstruction",), (4, 1), 36, 900, 120,
        {"political_power": 0.06, "research": 0.03},
        {"government_support": 3},
    ),
    _additional_focus(
        "regional_cooperation", "Региональное сотрудничество",
        "Укрепляет торговые связи и координацию с соседями.",
        ("diplomatic_corps",), (4, 2), 40, 1050, 140,
        {"taxes": 0.04, "production": 0.03},
        {"money": 500},
    ),
    _additional_focus(
        "economic_missions", "Экономические миссии",
        "Расширяет экспорт и обмен технологиями с зарубежными партнёрами.",
        ("regional_cooperation",), (4, 3), 44, 1200, 160,
        {"taxes": 0.08, "research": 0.04},
        {"development": 3},
    ),
    _additional_focus(
        "collective_security", "Система коллективной безопасности",
        "Готовит страну к совместной обороне и военному сотрудничеству.",
        ("regional_cooperation",), (4, 4), 48, 1350, 180,
        {"military": 0.05, "upkeep": 0.03, "readiness": 0.02},
        {"army_readiness": 3},
    ),
    _additional_focus(
        "international_institutes", "Международные институты",
        "Открывает общие исследовательские и дипломатические площадки.",
        ("economic_missions", "collective_security"), (4, 5),
        52, 1500, 200,
        {"research": 0.08, "political_power": 0.05},
        {"research_points": 10},
    ),
    _additional_focus(
        "world_cooperation", "Международное партнёрство",
        "Укрепляет долгосрочное сотрудничество в экономике и безопасности.",
        ("international_institutes",), (4, 6), 56, 1650, 220,
        {"taxes": 0.05, "production": 0.05, "stability": 0.01},
        {"government_support": 3},
    ),
)


ZOMBIE_POLITICAL_COURSES = (
    {
        "id": "outbreak_emergency_command",
        "name": "Единое командование кризисом",
        "description": "Сводит гражданскую и военную координацию в общий штаб.",
        "cost": 900, "political_power": 110, "days": 18,
        "requires": (), "position": (1, 0), "scenario": "zombie",
        "bonuses": {"military": 0.04, "stability": 0.015},
        "immediate": {"army_readiness": 5, "government_support": 3},
    },
    {
        "id": "outbreak_vaccine_program",
        "name": "Национальная программа вакцины",
        "description": "Финансирует лаборатории и массовый поиск устойчивости.",
        "cost": 1250, "political_power": 155, "days": 28,
        "requires": ("outbreak_emergency_command",),
        "position": (0, 1),
        "scenario": "zombie",
        "bonuses": {"research": 0.12, "taxes": -0.035},
        "immediate": {"research_points": 12},
    },
    {
        "id": "outbreak_quarantine_network",
        "name": "Континентальные карантины",
        "description": "Укрепляет рубежи, ограничивая торговлю и передвижение.",
        "cost": 1200, "political_power": 150, "days": 25,
        "requires": ("outbreak_emergency_command",),
        "position": (1, 1),
        "scenario": "zombie",
        "bonuses": {"military": 0.10, "upkeep": 0.06, "production": -0.03},
        "immediate": {"army_readiness": 7},
    },
    {
        "id": "outbreak_evacuation_network",
        "name": "Сеть эвакуационных коридоров",
        "description": "Снижает общественную напряжённость ценой бюджетных расходов.",
        "cost": 1150, "political_power": 145, "days": 24,
        "requires": ("outbreak_emergency_command",),
        "position": (2, 1),
        "scenario": "zombie",
        "bonuses": {"stability": 0.025, "support": 0.025, "taxes": -0.05},
        "immediate": {"unrest": -5, "government_support": 5},
    },
    {
        "id": "outbreak_field_trials",
        "name": "Полевые испытания вакцины",
        "description": "Ускоряет исследования, увеличивая содержание институтов.",
        "cost": 1600, "political_power": 195, "days": 35,
        "requires": ("outbreak_vaccine_program",), "position": (0, 2),
        "scenario": "zombie",
        "bonuses": {"research": 0.16, "upkeep": 0.04},
        "immediate": {"research_points": 20},
    },
    {
        "id": "outbreak_global_immunization",
        "name": "План массовой иммунизации",
        "description": "Снижает недовольство и укрепляет доверие общества.",
        "cost": 2100, "political_power": 245, "days": 42,
        "requires": ("outbreak_field_trials",), "position": (0, 3),
        "scenario": "zombie",
        "bonuses": {"support": 0.035, "stability": 0.025, "unrest": -0.025},
        "immediate": {"government_support": 7, "unrest": -6},
    },
    {
        "id": "outbreak_fortified_corridors",
        "name": "Укреплённые коридоры снабжения",
        "description": "Усиливает оборону важных маршрутов, повышая её цену.",
        "cost": 1550, "political_power": 185, "days": 32,
        "requires": ("outbreak_quarantine_network",), "position": (1, 2),
        "scenario": "zombie",
        "bonuses": {"military": 0.12, "readiness": 0.05, "upkeep": 0.07},
        "immediate": {"army_readiness": 5},
    },
    {
        "id": "outbreak_counteroffensive",
        "name": "Континентальное контрнаступление",
        "description": "Повышает боеспособность, усиливая нагрузку от войны.",
        "cost": 2200, "political_power": 260, "days": 45,
        "requires": ("outbreak_fortified_corridors",), "position": (1, 3),
        "scenario": "zombie",
        "bonuses": {"military": 0.16, "readiness": 0.06, "unrest": 0.015},
        "immediate": {"army_readiness": 8, "war_support": 5},
    },
    {
        "id": "outbreak_civil_defense",
        "name": "Гражданская защита населения",
        "description": "Снижает потери стабильности и повышает поддержку.",
        "cost": 1500, "political_power": 180, "days": 30,
        "requires": ("outbreak_evacuation_network",), "position": (2, 2),
        "scenario": "zombie",
        "bonuses": {"stability": 0.025, "support": 0.03, "unrest": -0.02},
        "immediate": {"stability": 4, "government_support": 5},
    },
    {
        "id": "outbreak_joint_operations",
        "name": "Международные совместные операции",
        "description": "Объединяет армии и исследовательские центры союзников.",
        "cost": 2150, "political_power": 255, "days": 44,
        "requires": ("outbreak_civil_defense",), "position": (2, 3),
        "scenario": "zombie",
        "bonuses": {"military": 0.10, "research": 0.10, "political_power": 0.05},
        "immediate": {"army_readiness": 7, "research_points": 15},
    },
    {
        "id": "horde_mutation_program",
        "name": "Программа адаптации орды",
        "description": "Ускоряет эволюцию заражённых и усиливает наступление.",
        "cost": 900, "political_power": 110, "days": 20,
        "requires": (), "position": (3, 0), "scenario": "zombie",
        "country": "zombies",
        "bonuses": {"military": 0.06, "readiness": 0.03},
        "immediate": {"army_readiness": 4},
    },
    {
        "id": "horde_swarm_tactics",
        "name": "Тактика бесконечного роя",
        "description": "Повышает натиск орды ценой управляемости.",
        "cost": 1450, "political_power": 170, "days": 30,
        "requires": ("horde_mutation_program",),
        "choice_group": "horde_evolution", "position": (2, 1),
        "scenario": "zombie", "country": "zombies",
        "bonuses": {"military": 0.12, "war_support": 0.03, "unrest": 0.01},
        "immediate": {},
    },
    {
        "id": "horde_hardened_hosts",
        "name": "Устойчивые носители",
        "description": "Снижает влияние потерь и усиливает восстановление армии.",
        "cost": 1450, "political_power": 170, "days": 30,
        "requires": ("horde_mutation_program",),
        "choice_group": "horde_evolution", "position": (3, 1),
        "scenario": "zombie", "country": "zombies",
        "bonuses": {"military": 0.08, "war_exhaustion": -0.10},
        "immediate": {},
    },
    _additional_focus(
        "outbreak_lab_network", "Сеть полевых лабораторий",
        "Расширяет испытания вакцины и обмен научными данными.",
        ("outbreak_global_immunization",), (0, 4), 48, 1900, 215,
        {"research": 0.16, "stability": 0.01},
        {"research_points": 15}, scenario="zombie",
    ),
    _additional_focus(
        "outbreak_vaccine_production", "Массовое производство вакцины",
        "Подготавливает заводы к выпуску и распределению препарата.",
        ("outbreak_lab_network",), (0, 5), 55, 2200, 250,
        {"research": 0.12, "production": 0.06},
        {"industry": 6}, scenario="zombie",
    ),
    _additional_focus(
        "outbreak_supply_routes", "Защищённые маршруты снабжения",
        "Сохраняет поставки и поддерживает войска на передовой.",
        ("outbreak_counteroffensive",), (1, 4), 48, 1900, 215,
        {"military": 0.06, "upkeep": -0.04, "readiness": 0.04},
        {"army_readiness": 5}, scenario="zombie",
    ),
    _additional_focus(
        "outbreak_last_stand", "Последний рубеж",
        "Укрепляет оборону и мобилизует общество перед решающей борьбой.",
        ("outbreak_supply_routes",), (1, 5), 55, 2200, 250,
        {"military": 0.12, "stability": -0.02},
        {"war_support": 8}, scenario="zombie",
    ),
    _additional_focus(
        "outbreak_recovery_centers", "Центры восстановления",
        "Организует помощь перемещённым жителям и поддержку союзников.",
        ("outbreak_joint_operations",), (2, 4), 48, 1800, 205,
        {"stability": 0.03, "support": 0.04, "unrest": -0.02},
        {"government_support": 5, "unrest": -5}, scenario="zombie",
    ),
    _additional_focus(
        "outbreak_reconstruction", "Восстановление регионов",
        "Возвращает гражданскую экономику и инфраструктуру к работе.",
        ("outbreak_recovery_centers",), (2, 5), 55, 2100, 245,
        {"production": 0.08, "taxes": 0.05},
        {"development": 5}, scenario="zombie",
    ),
    _additional_focus(
        "horde_swarm_evolution", "Эволюция бесконечного роя",
        "Усиливает наступление заражённых, увеличивая потребление ресурсов.",
        ("horde_swarm_tactics",), (2, 2), 40, 1700, 190,
        {"military": 0.14, "upkeep": 0.05},
        {"army_readiness": 5}, scenario="zombie", country="zombies",
    ),
    _additional_focus(
        "horde_host_resilience", "Живучесть носителей",
        "Снижает влияние потерь и поддерживает боеспособность орды.",
        ("horde_hardened_hosts",), (3, 2), 40, 1700, 190,
        {"war_exhaustion": -0.12, "readiness": 0.05},
        {"army_readiness": 4}, scenario="zombie", country="zombies",
    ),
    _additional_focus(
        "horde_total_infection", "Тотальное заражение",
        "Расширяет натиск орды и усиливает давление на выживших.",
        ("horde_swarm_evolution",), (2, 3), 50, 2100, 230,
        {"military": 0.16, "war_support": 0.04, "unrest": 0.015},
        {"war_support": 5}, scenario="zombie", country="zombies",
    ),
    _additional_focus(
        "horde_adaptive_hosts", "Адаптивные носители",
        "Ускоряет восстановление орды и снижает усталость от боёв.",
        ("horde_host_resilience",), (3, 3), 50, 2100, 230,
        {"military": 0.12, "war_exhaustion": -0.15},
        {"army_readiness": 6}, scenario="zombie", country="zombies",
    ),
)

WW2_NATIONAL_POLITICAL_DATA = {
    "germany": {
        "root": "Народный фронт Германии",
        "reform": "Гражданское правительство",
        "reform_description": "Подготовить переход к представительному правлению и восстановлению институтов.",
        "resistance": "Подпольная сеть сопротивления",
        "resistance_description": "Связать противников режима и подготовить смену власти.",
        "uprising": "Восстание против режима",
        "ideology": "democracy",
        "bonuses": {"stability": 0.02, "support": 0.025},
    },
    "ussr": {
        "root": "Обновление советского курса",
        "reform": "Советы и местное самоуправление",
        "reform_description": "Передать больше полномочий местным советам и снизить напряжённость.",
        "resistance": "Гражданское сопротивление",
        "resistance_description": "Создать коалицию противников действующей власти.",
        "uprising": "Восстание за новую республику",
        "ideology": "democracy",
        "bonuses": {"stability": 0.025, "unrest": -0.02},
    },
    "uk": {
        "root": "Британская военная коалиция",
        "reform": "Парламентское единство",
        "reform_description": "Укрепить парламентскую коалицию и поддержку населения.",
        "resistance": "Лига свободной Британии",
        "resistance_description": "Организовать движение против кабинета и за смену власти.",
        "uprising": "Народное восстание",
        "ideology": "communism",
        "bonuses": {"support": 0.03, "war_support": 0.02},
    },
    "france": {
        "root": "Французское национальное обновление",
        "reform": "Реформа Республики",
        "reform_description": "Укрепить республиканские институты и восстановить доверие.",
        "resistance": "Совет национального сопротивления",
        "resistance_description": "Объединить оппозицию вокруг альтернативного правительства.",
        "uprising": "Освободительное восстание",
        "ideology": "democracy",
        "bonuses": {"stability": 0.025, "support": 0.02},
    },
    "italy": {
        "root": "Итальянский национальный совет",
        "reform": "Республиканская реформа",
        "reform_description": "Подготовить переход к гражданскому правлению и восстановить институты.",
        "resistance": "Комитет освобождения",
        "resistance_description": "Скоординировать противников режима и организовать переход власти.",
        "uprising": "Восстание за освобождение",
        "ideology": "democracy",
        "bonuses": {"stability": 0.02, "unrest": -0.02},
    },
    "poland": {
        "root": "Польское подпольное государство",
        "reform": "Национальное представительство",
        "reform_description": "Укрепить гражданское управление и связь между регионами.",
        "resistance": "Армия Крайова",
        "resistance_description": "Организовать подпольные штабы и подготовить единое выступление.",
        "uprising": "Варшавское восстание",
        "ideology": "democracy",
        "bonuses": {"military": 0.025, "support": 0.02},
    },
    "japan": {
        "root": "Имперский политический пересмотр",
        "reform": "Гражданский кабинет",
        "reform_description": "Вернуть политические решения гражданскому кабинету.",
        "resistance": "Движение за мир",
        "resistance_description": "Объединить сторонников перемирия и смены военного руководства.",
        "uprising": "Восстание за гражданское правление",
        "ideology": "democracy",
        "bonuses": {"stability": 0.02, "unrest": -0.015},
    },
    "usa": {
        "root": "Американский общественный договор",
        "reform": "Расширение гражданских прав",
        "reform_description": "Расширить участие граждан и укрепить доверие к институтам.",
        "resistance": "Движение народных комитетов",
        "resistance_description": "Сформировать оппозиционную коалицию и альтернативные советы.",
        "uprising": "Восстание за новую республику",
        "ideology": "communism",
        "bonuses": {"support": 0.03, "stability": 0.02},
    },
    "china": {
        "root": "Китайский фронт национального единства",
        "reform": "Гражданская коалиция",
        "reform_description": "Укрепить коалиционное управление и объединить региональные силы.",
        "resistance": "Народные комитеты",
        "resistance_description": "Объединить оппозиционные организации и подготовить выступление.",
        "uprising": "Восстание за национальное единство",
        "ideology": "communism",
        "bonuses": {"support": 0.035, "military": 0.02},
    },
    "czechoslovakia": {
        "root": "Чехословацкий национальный совет",
        "reform": "Обновление республики",
        "reform_description": "Восстановить представительные институты и региональное самоуправление.",
        "resistance": "Сеть национального сопротивления",
        "resistance_description": "Скоординировать подполье и подготовить смену власти.",
        "uprising": "Пражское восстание",
        "ideology": "democracy",
        "bonuses": {"stability": 0.025, "support": 0.02},
    },
    "yugoslavia": {
        "root": "Югославский совет освобождения",
        "reform": "Федеральное соглашение",
        "reform_description": "Передать полномочия республикам и снизить внутренние противоречия.",
        "resistance": "Партизанский штаб",
        "resistance_description": "Объединить сопротивление и подготовить выступление против правительства.",
        "uprising": "Восстание народного освобождения",
        "ideology": "communism",
        "bonuses": {"military": 0.025, "stability": 0.02},
    },
}


def _build_ww2_national_political_courses(country_id, data):
    prefix = f"ww2_{country_id}_politics"
    direction = f"{prefix}_direction"
    root_id = f"{prefix}_root"
    resistance_id = f"{prefix}_resistance"
    return (
        _additional_focus(
            root_id, data["root"],
            "Открывает национальную политическую программу этой страны.",
            ("national_reconstruction",), (0, 13), 38, 1050, 145,
            {"political_power": 0.04}, {"government_support": 3},
            scenario="ww2", country=country_id,
        ),
        _additional_focus(
            f"{prefix}_reform", data["reform"], data["reform_description"],
            (root_id,), (0, 14), 46, 1350, 175,
            data["bonuses"], {"stability": 3},
            scenario="ww2", country=country_id,
            choice_group=direction,
        ),
        _additional_focus(
            resistance_id, data["resistance"], data["resistance_description"],
            (root_id,), (1, 14), 48, 1400, 185,
            {"political_power": 0.03, "unrest": 0.01},
            {"government_support": -3},
            scenario="ww2", country=country_id,
            choice_group=direction, player_only=True, min_unrest=20,
        ),
        _additional_focus(
            f"{prefix}_uprising", data["uprising"],
            "Поднять восстание, отделить подконтрольную территорию и продолжить кампанию за повстанцев.",
            (resistance_id,), (1, 15), 35, 1200, 160,
            {"military": 0.04, "war_support": 0.03},
            {"army_readiness": 5},
            scenario="ww2", country=country_id,
            player_only=True, start_rebellion=True,
            min_unrest=30, min_territories=2,
            requires_no_wars=True, rebel_ideology=data["ideology"],
        ),
    )


WW2_NATIONAL_POLITICAL_COURSES = {
    country_id: _build_ww2_national_political_courses(country_id, data)
    for country_id, data in WW2_NATIONAL_POLITICAL_DATA.items()
}

COURSE_DURATION_MULTIPLIER = 2
ALL_POLITICAL_COURSES = (
    POLITICAL_COURSES + ZOMBIE_POLITICAL_COURSES
    + tuple(
        course
        for country_courses in WW2_NATIONAL_POLITICAL_COURSES.values()
        for course in country_courses
    )
)
for course in ALL_POLITICAL_COURSES:
    course["days"] *= COURSE_DURATION_MULTIPLIER
    course.pop("cost", None)
    course.pop("political_power", None)

COURSES_BY_ID = {
    course["id"]: course
    for course in ALL_POLITICAL_COURSES
}


def political_courses_for(scenario_id, country_id=None, country_name=None):
    courses = (
        ZOMBIE_POLITICAL_COURSES
        if scenario_id == "zombie" else POLITICAL_COURSES
    )
    if country_id:
        shared = tuple(
            course for course in courses
            if not course.get("country") or course["country"] == country_id
        )
        national = ()
        if scenario_id == "ww2":
            national = WW2_NATIONAL_POLITICAL_COURSES.get(country_id)
            if national is None:
                data = {
                    "root": f"{country_name or country_id}: национальная программа",
                    "reform": f"{country_name or country_id}: государственная реформа",
                    "reform_description": (
                        "Укрепить национальные институты, промышленность "
                        "и общественную поддержку."
                    ),
                    "resistance": f"{country_name or country_id}: движение сопротивления",
                    "resistance_description": (
                        "Объединить оппозицию и подготовить смену власти."
                    ),
                    "uprising": f"{country_name or country_id}: народное восстание",
                    "ideology": "democracy",
                    "bonuses": {"stability": 0.02, "support": 0.02},
                }
                national = _build_ww2_national_political_courses(
                    country_id, data
                )
                for course in national:
                    course["days"] *= COURSE_DURATION_MULTIPLIER
                    course.pop("cost", None)
                    course.pop("political_power", None)
                    COURSES_BY_ID[course["id"]] = course
                WW2_NATIONAL_POLITICAL_COURSES[country_id] = national
        return shared + national
    return courses


def political_course_bonuses(completed_courses):
    bonuses = {}
    for course_id in completed_courses:
        course = COURSES_BY_ID.get(course_id)
        if not course:
            continue
        if course.get("pact_type"):
            continue
        for key, value in course["bonuses"].items():
            bonuses[key] = bonuses.get(key, 0) + value
    return bonuses


def course_branch_locked(completed_courses, course_id):
    course = COURSES_BY_ID.get(course_id)
    if not course or not course.get("choice_group"):
        return False
    return any(
        other_id != course_id
        and other.get("choice_group") == course["choice_group"]
        and other_id in completed_courses
        for other_id, other in COURSES_BY_ID.items()
    )


def course_available(world, country, course_id):
    courses = world.political_courses_for(country.id)
    course = COURSES_BY_ID.get(course_id)
    if (
        not course
        or course not in courses
        or course_id in country.political_policies
        or country.active_political_course
        or course_branch_locked(country.political_policies, course_id)
        or any(required not in country.political_policies for required in course["requires"])
    ):
        return False
    if course.get("country") and course["country"] not in (
        country.id, country.rebellion_origin
    ):
        return False
    if course.get("scenario") and world.scenario_id != course["scenario"]:
        return False
    if world.scenario_id == "zombie" and course.get("scenario") != "zombie":
        return False
    if course.get("player_only") and country.id != world.player_id:
        return False
    if course.get("min_unrest", 0) > country.unrest:
        return False
    if (
        course.get("min_territories", 0)
        > world.territory_count(country.id)
    ):
        return False
    if course.get("requires_no_wars") and country.wars:
        return False
    if course.get("start_rebellion") and country.rebellion_origin:
        return False
    if course.get("min_year") and world.year < course["min_year"]:
        return False
    partner_id = course.get("partner")
    if partner_id:
        partner = world.countries.get(partner_id)
        if not partner or partner.is_defeated or world.war_between(country.id, partner_id):
            return False
        if partner.pacts.get(country.id, 0) > world.absolute_day():
            return False
        pact_type = course.get("pact_type", "non_aggression")
        if pact_type == "alliance" and (
            country.alliance or partner.alliance or country.wars or partner.wars
        ):
            return False
        if (
            pact_type == "trade"
            and (
                country.id in partner.treaties
                or partner_id in country.treaties
            )
        ):
            return False
    return True
