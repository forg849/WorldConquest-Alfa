import gzip
import json
import math
import os
import random
import re
from collections import defaultdict
from datetime import date, timedelta
from itertools import combinations
from .diplomacy import Diplomacy
from .time_system import TimeSystem
from .ai import AISystem
from .events import EventSystem
from .ideology import (
    adopt, develop as develop_ideology, validate_development,
)
from .ideology import ideology_bonuses
from .technology import (
    LEGACY_TECH_TREE, NATIONAL_FOUNDATION_ID, TECH_TREE,
    division_technology_bonuses,
    national_foundation_tree, national_ww2_technology_tree, research,
    technology_bonuses, validate_research,
    ww2_core_technology_id,
)
from .country import Country
from .war import War
from .political_courses import (
    COURSE_DURATION_MULTIPLIER, COURSES_BY_ID, course_available,
    political_courses_for,
)
from .emergency_measures import (
    EMERGENCY_MEASURE_TREE, EMERGENCY_MEASURES_BY_ID,
    emergency_measure_available, emergency_measure_bonuses,
)
from .decision_events import DECISION_EVENTS_BY_ID
from .zombie_mode import ideology_options, ideology_tree, technology_tree
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import DATA_DIR

GENERAL_LIMIT = 4
GENERAL_COST_MONEY = 1200
GENERAL_COST_POLITICAL_POWER = 65
HISTORICAL_REGION_BUCKET_SIZE = 64
GENERAL_ATTACK_BONUS = 0.05
DIVISION_TEMPLATES = {
    "infantry": {
        "name": "Пехотная дивизия",
        "attack": 6.1,
        "defense": 8.2,
        "training_days": 45,
        "cost": 900,
        "components": {
            "manpower": 10000,
            "rifles": 800,
            "support": 80,
            "artillery": 40,
            "tanks": 0,
        },
    },
    "armor": {
        "name": "Танковая дивизия",
        "attack": 11.4,
        "defense": 7.2,
        "training_days": 90,
        "cost": 2400,
        "components": {
            "manpower": 7000,
            "rifles": 300,
            "support": 120,
            "artillery": 80,
            "tanks": 80,
        },
    },
}
TERRAIN_NAMES = {"plains", "hills", "mountains"}
SMALL_PROVINCE_MAX_DIMENSION = 2.5
TERRAIN_DEFENSE_MULTIPLIER = {
    "plains": 1.0,
    "hills": 1.15,
    "mountains": 1.35,
}
TERRAIN_ATTACK_MULTIPLIER = {
    "plains": 1.0,
    "hills": 0.9,
    "mountains": 0.8,
}
MOUNTAIN_ZONES = (
    (-130, 30, -103, 65),  # Rockies
    (-82, -57, -65, 12),  # Andes
    (5, 43, 18, 49),  # Alps
    (-2, 41, 4, 44),  # Pyrenees
    (17, 43, 29, 51),  # Carpathians
    (37, 39, 51, 47),  # Caucasus
    (42, 25, 56, 39),  # Zagros
    (67, 25, 101, 39),  # Himalayas and Hindu Kush
    (92, 24, 108, 36),  # Tibetan Plateau
    (127, 29, 146, 47),  # Japanese ranges
    (26, -35, 33, -23),  # Drakensberg
    (34, 4, 43, 17),  # Ethiopian Highlands
)
HILL_ZONES = (
    (-90, 29, -72, 49),  # Appalachians
    (4, 55, 20, 72),  # Scandinavian highlands
    (50, 49, 64, 71),  # Urals
)
ENTRENCHMENT_PER_DAY = 0.05
MAX_ENTRENCHMENT = 0.30
WINTER_ATTACK_MULTIPLIER = 0.85
WINTER_SUPPLY_LOSS = 5.0
DIVISION_SUPPLY_USE = {"infantry": 1.0, "armor": 2.0}
SEA_CELL_SIZE = 12
SEA_GRID_ROWS = math.ceil(640 / SEA_CELL_SIZE)
SEA_GRID_COLUMNS = math.ceil(1280 / SEA_CELL_SIZE)
SEA_PASSAGES = (
    ((-8, 36), (-4, 36)),  # Gibraltar
    ((26, 40), (30, 42)),  # Bosporus
)
NAVAL_SHIP_TYPES = {
    "transport": {
        "name": "Транспортный корабль",
        "capacity": 4,
        "cost": 2600,
        "technology": "transport",
    },
    "landing_craft": {
        "name": "Десантный корабль",
        "capacity": 8,
        "cost": 4300,
        "technology": "landing_craft",
    },
}
BUILDING_TYPES = {
    "civil_factory": {
        "name": "Гражданский завод", "cost": 1600, "days": 45,
        "effect": "Промышленность и налоговый доход",
        "factory": True, "industry": 4,
    },
    "military_factory": {
        "name": "Военный завод", "cost": 1900, "days": 55,
        "effect": "Промышленность и выпуск военного снаряжения",
        "factory": True, "industry": 4,
    },
    "infrastructure": {
        "name": "Инфраструктура", "cost": 800, "days": 24,
        "effect": "Производительность, продовольствие и исследования",
        "development": 3,
    },
    "farm": {
        "name": "Ферма", "cost": 950, "days": 30,
        "effect": "Продовольствие и устойчивость",
        "farms": 3,
    },
    "power_plant": {
        "name": "Электростанция", "cost": 1300, "days": 38,
        "effect": "Энергия и производительность промышленности",
        "power_plants": 2,
    },
    "port": {
        "name": "Порт", "cost": 1800, "days": 50,
        "effect": "Морская торговля и снабжение",
        "port": True,
    },
    "shipyard": {
        "name": "Верфь", "cost": 2500, "days": 70,
        "effect": "Снижение цены строительства кораблей",
        "shipyard": True,
    },
}
BUILDING_KINDS = tuple(BUILDING_TYPES)
FACTORY_LIMIT_PER_PROVINCE = 7
ZOMBIE_STARTING_DIVISION_MULTIPLIER = 2
ZOMBIE_DIVISION_TRAINING_DAYS = 5
ZOMBIE_DIVISION_RECRUITMENT_INTERVAL = 3
ZOMBIE_DIVISION_QUEUE_LIMIT = 12
DIVISION_COMPONENT_NAMES = {
    "manpower": "Личный состав",
    "rifles": "Стрелковое оружие",
    "support": "Снаряжение",
    "artillery": "Артиллерия",
    "tanks": "Танки",
    "supplies": "Снабжение",
}


class Region:
    def __init__(self, data):
        self.id = data["id"]
        self.unit_id = data.get("unit_id", self.id)
        self.name = data["name"]
        self.owner = data["owner"]
        self.initial_owner = data.get("initial_owner", self.owner)
        self.occupied = data.get("occupied", False)
        self.terrain = data.get("terrain", "plains")
        source_polygons = data.get("polygons", [data["points"]])
        self.polygons = [[tuple(point) for point in polygon] for polygon in source_polygons]
        self.points = [tuple(point) for point in data.get("points", self.polygons[0])]
        self.render_points = [tuple(point) for point in data.get("render_points", self.points)]
        self.fine_points = [tuple(point) for point in data.get("fine_points", self.render_points)]
        self.render_polygons = [
            [tuple(point) for point in polygon]
            for polygon in data.get("render_polygons", self.polygons)
        ]
        self.development = 50
        self.buildings = dict(data.get("buildings", {}))
        self.building_damage = int(data.get("building_damage", 0))
        self.label_point = tuple(data["label_point"]) if data.get("label_point") else None
        all_points = [point for polygon in self.polygons for point in polygon]
        self.bounds = (
            min(point[0] for point in all_points),
            min(point[1] for point in all_points),
            max(point[0] for point in all_points),
            max(point[1] for point in all_points),
        )

    def to_dict(self):
        return {"id": self.id, "name": self.name, "owner": self.owner,
                "initial_owner": self.initial_owner,
                "points": [list(point) for point in self.points],
                "development": self.development,
                "buildings": dict(self.buildings),
                "building_damage": self.building_damage,
                "occupied": self.occupied,
                "terrain": self.terrain,
                "label_point": list(self.label_point) if self.label_point else None}


ISO_ALIASES = {
    "USA": "usa", "CAN": "canada", "MEX": "mexico", "BRA": "brazil",
    "ARG": "argentina", "GBR": "uk", "FRA": "france", "DEU": "germany",
    "ESP": "spain", "ITA": "italy", "RUS": "russia", "TUR": "turkey",
    "EGY": "egypt", "DZA": "algeria", "NGA": "nigeria", "ZAF": "southafrica",
    "SAU": "saudi", "IRN": "iran", "IND": "india", "CHN": "china",
    "JPN": "japan", "KOR": "korea", "IDN": "indonesia", "AUS": "australia",
    "SWE": "sweden", "POL": "poland", "NLD": "netherlands",
    "BEL": "belgium", "PRT": "portugal", "AUT": "austria",
    "CZE": "czechia", "SVK": "slovakia", "SRB": "serbia",
}

CAPITAL_COORDINATES = {
    "usa": (-77.0365, 38.8977), "canada": (-75.6972, 45.4215),
    "mexico": (-99.1332, 19.4326), "brazil": (-47.8825, -15.7942),
    "argentina": (-58.3816, -34.6037), "uk": (-0.1276, 51.5072),
    "france": (2.3522, 48.8566), "germany": (13.4050, 52.5200),
    "spain": (-3.7038, 40.4168), "italy": (12.4964, 41.9028),
    "russia": (37.6173, 55.7558), "ussr": (37.6173, 55.7558),
    "turkey": (32.8597, 39.9334), "egypt": (31.2357, 30.0444),
    "algeria": (3.0588, 36.7538), "nigeria": (7.3986, 9.0765),
    "southafrica": (28.2293, -25.7479), "saudi": (46.6753, 24.7136),
    "iran": (51.3890, 35.6892), "india": (77.2090, 28.6139),
    "china": (116.4074, 39.9042), "japan": (139.6917, 35.6895),
    "korea": (126.9780, 37.5665), "indonesia": (106.8456, -6.2088),
    "australia": (149.1300, -35.2809), "sweden": (18.0686, 59.3293),
    "poland": (21.0122, 52.2297), "netherlands": (4.9041, 52.3676),
    "belgium": (4.3517, 50.8503), "portugal": (-9.1393, 38.7223),
    "austria": (16.3738, 48.2082), "czechia": (14.4378, 50.0755),
    "czechoslovakia": (14.4378, 50.0755), "slovakia": (17.1077, 48.1486),
    "serbia": (20.4489, 44.7866), "yugoslavia": (20.4489, 44.7866),
    "ukraine": (30.5234, 50.4501), "ukr": (30.5234, 50.4501),
    "belarus": (27.5615, 53.9006),
    "dnk": (12.5683, 55.6761), "tibet": (91.1325, 29.6525),
    "norway": (10.7522, 59.9139), "finland": (24.9384, 60.1699),
    "greece": (23.7275, 37.9838), "romania": (26.1025, 44.4268),
    "bulgaria": (23.3219, 42.6977), "georgia": (44.7833, 41.7151),
    "iraq": (44.3661, 33.3152), "syria": (36.2765, 33.5138),
    "afghanistan": (69.2075, 34.5553), "pakistan": (73.0479, 33.6844),
    "bangladesh": (90.4125, 23.8103), "thailand": (100.5018, 13.7563),
    "vietnam": (105.8342, 21.0278), "mongolia": (106.9057, 47.8864),
    "new-zealand": (174.7633, -41.2865),
    "eu": (2.3522, 48.8566), "zombies": (114.3050, 30.5930),
}

CAPITAL_CITY_NAMES = {
    "usa": "Washington", "canada": "Ottawa", "mexico": "Mexico City",
    "brazil": "Brasilia", "argentina": "Buenos Aires", "uk": "London",
    "france": "Paris", "germany": "Berlin", "spain": "Madrid",
    "italy": "Rome", "russia": "Moscow", "ussr": "Moscow",
    "turkey": "Ankara", "egypt": "Cairo", "algeria": "Algiers",
    "nigeria": "Abuja", "southafrica": "Pretoria", "saudi": "Riyadh",
    "iran": "Tehran", "india": "New Delhi", "china": "Beijing",
    "japan": "Tokyo", "korea": "Seoul", "indonesia": "Jakarta",
    "australia": "Canberra", "sweden": "Stockholm", "poland": "Warsaw",
    "netherlands": "Amsterdam", "belgium": "Brussels",
    "portugal": "Lisbon", "austria": "Vienna", "czechia": "Prague",
    "czechoslovakia": "Prague", "slovakia": "Bratislava",
    "serbia": "Belgrade", "yugoslavia": "Belgrade", "ukraine": "Kyiv",
    "ukr": "Kyiv", "belarus": "Minsk", "dnk": "Copenhagen",
    "tibet": "Lhasa", "norway": "Oslo", "finland": "Helsinki",
    "greece": "Athens", "romania": "Bucharest", "bulgaria": "Sofia",
    "georgia": "Tbilisi", "iraq": "Baghdad", "syria": "Damascus",
    "afghanistan": "Kabul", "pakistan": "Islamabad",
    "bangladesh": "Dhaka", "thailand": "Bangkok", "vietnam": "Hanoi",
    "mongolia": "Ulaanbaatar", "new-zealand": "Wellington",
    "eu": "Brussels", "zombies": "Wuhan",
}

MAJOR_CITY_COORDINATES = (
    ("New York", -74.0060, 40.7128), ("Los Angeles", -118.2437, 34.0522),
    ("Chicago", -87.6298, 41.8781), ("Houston", -95.3698, 29.7604),
    ("Miami", -80.1918, 25.7617), ("San Francisco", -122.4194, 37.7749),
    ("Seattle", -122.3321, 47.6062), ("Boston", -71.0589, 42.3601),
    ("Toronto", -79.3832, 43.6532), ("Montreal", -73.5673, 45.5019),
    ("Vancouver", -123.1207, 49.2827), ("Monterrey", -100.3161, 25.6866),
    ("Guadalajara", -103.3496, 20.6597), ("Sao Paulo", -46.6333, -23.5505),
    ("Rio de Janeiro", -43.1729, -22.9068),
    ("Buenos Aires", -58.3816, -34.6037),
    ("London", -0.1276, 51.5072), ("Manchester", -2.2426, 53.4808),
    ("Edinburgh", -3.1883, 55.9533), ("Paris", 2.3522, 48.8566),
    ("Lyon", 4.8357, 45.7640), ("Marseille", 5.3698, 43.2965),
    ("Bordeaux", -0.5792, 44.8378), ("Berlin", 13.4050, 52.5200),
    ("Hamburg", 9.9937, 53.5511), ("Munich", 11.5820, 48.1351),
    ("Frankfurt", 8.6821, 50.1109), ("Madrid", -3.7038, 40.4168),
    ("Barcelona", 2.1734, 41.3851), ("Rome", 12.4964, 41.9028),
    ("Milan", 9.1900, 45.4642), ("Naples", 14.2681, 40.8518),
    ("Moscow", 37.6173, 55.7558), ("Saint Petersburg", 30.3351, 59.9343),
    ("Istanbul", 28.9784, 41.0082), ("Izmir", 27.1428, 38.4237),
    ("Cairo", 31.2357, 30.0444), ("Alexandria", 29.9187, 31.2001),
    ("Casablanca", -7.5898, 33.5731), ("Dakar", -17.4677, 14.7167),
    ("Abidjan", -5.5471, 5.3600), ("Lagos", 3.3792, 6.5244),
    ("Kinshasa", 15.2663, -4.4419), ("Nairobi", 36.8219, -1.2921),
    ("Addis Ababa", 38.7578, 8.9806), ("Khartoum", 32.5599, 15.5007),
    ("Dar es Salaam", 39.2083, -6.7924),
    ("Johannesburg", 28.0473, -26.2041),
    ("Cape Town", 18.4241, -33.9249), ("Mumbai", 72.8777, 19.0760),
    ("Kolkata", 88.3639, 22.5726), ("Chennai", 80.2707, 13.0827),
    ("Bengaluru", 77.5946, 12.9716), ("Karachi", 67.0099, 24.8615),
    ("Lahore", 74.3587, 31.5204), ("Shanghai", 121.4737, 31.2304),
    ("Guangzhou", 113.2644, 23.1291), ("Wuhan", 114.3050, 30.5928),
    ("Chengdu", 104.0665, 30.5723), ("Osaka", 135.5023, 34.6937),
    ("Busan", 129.0756, 35.1796), ("Surabaya", 112.7521, -7.2575),
    ("Bangkok", 100.5018, 13.7563), ("Ho Chi Minh City", 106.6297, 10.8231),
    ("Manila", 120.9842, 14.5995), ("Tehran", 51.3890, 35.6892),
    ("Jeddah", 39.1925, 21.4858), ("Baghdad", 44.3661, 33.3152),
    ("Sydney", 151.2093, -33.8688), ("Melbourne", 144.9631, -37.8136),
    ("Brisbane", 153.0251, -27.4698), ("Auckland", 174.7633, -36.8485),
)

MAP_PALETTE = (
    (187, 111, 106), (116, 154, 174), (197, 164, 103), (132, 163, 121),
    (165, 134, 168), (196, 137, 112), (116, 159, 151), (177, 150, 111),
    (131, 147, 184), (194, 150, 158), (153, 165, 115), (177, 132, 105),
    (121, 158, 188), (190, 169, 119), (152, 137, 178), (123, 164, 132),
    (204, 157, 111), (146, 162, 174), (184, 128, 138), (156, 169, 133),
)

COUNTRY_COLOR_OVERRIDES = {
    "austria": (230, 230, 218),
    "belarus": (57, 146, 75),
    "belgium": (220, 184, 56),
    "blr": (57, 146, 75),
    "bgr": (84, 143, 78),
    "bulgaria": (84, 143, 78),
    "china": (196, 157, 49),
    "czechia": (129, 75, 170),
    "czechoslovakia": (129, 75, 170),
    "eu": (74, 114, 158),
    "france": (53, 105, 182),
    "germany": (34, 35, 38),
    "greece": (77, 132, 180),
    "grc": (77, 132, 180),
    "hun": (224, 130, 43),
    "hungary": (224, 130, 43),
    "italy": (55, 139, 82),
    "japan": (187, 58, 63),
    "netherlands": (226, 128, 64),
    "poland": (181, 54, 67),
    "portugal": (47, 127, 75),
    "romania": (188, 108, 58),
    "russia": (190, 44, 52),
    "rou": (188, 108, 58),
    "slovakia": (143, 94, 177),
    "spain": (212, 174, 49),
    "turkey": (170, 61, 58),
    "uk": (67, 104, 171),
    "ukr": (39, 171, 180),
    "ukraine": (39, 171, 180),
    "usa": (65, 105, 165),
    "ussr": (190, 44, 52),
    "yugoslavia": (66, 145, 145),
}

ZOMBIE_OUTBREAK_COUNTRIES_BY_CONTINENT = {
    "north_america": ("canada", "mexico"),
    "south_america": ("brazil", "argentina"),
    "europe": ("eu",),
    "africa": ("algeria", "egypt", "nigeria", "southafrica"),
    "asia": (
        "india", "japan", "korea", "iran", "saudi", "indonesia",
        "pakistan", "vietnam", "thailand", "turkey",
    ),
    "oceania": ("australia",),
}

class World:
    def __init__(self):
        self.countries = {}
        self.regions = []
        self.detailed_regions = []
        self._historical_region_grid = None
        self.regions_by_id = {}
        self.provinces = []
        self.provinces_by_id = {}
        self.province_index = {}
        self.province_bucket_size = 32
        self.province_neighbors = {}
        self.province_aliases = {}
        self.merged_province_segments = {}
        self.province_country_ids = set()
        self.capital_provinces = {}
        self.cities = []
        self.city_provinces = set()
        self.cities_by_province = {}
        self.division_spawn_provinces = {}
        self.region_border_segments = {}
        self.province_border_segments = {}
        self.region_neighbors = {}
        self.country_neighbors = {}
        self.region_counts = {}
        self.province_counts = {}
        self.wars = {}
        self.war_counter = 0
        self.division_stacks = {}
        self.ships = {}
        self.ship_counter = 0
        self.construction_queues = {}
        self.sea_cells = {}
        self.sea_cell_neighbors = {}
        self.province_sea_cells = {}
        self._technology_tree_cache = {}
        self._front_cache = {}
        self.map_revision = 0
        self.map_labels = {}
        self.capital_provinces = {}
        self.player_id = None
        self.day = 0
        self.year = 2026
        self.scenario_id = "modern"
        self.scenario_name = "Современный мир"
        self.scenario_outcome = None
        self.zombie_breach_ready_day = 0
        self.zombie_readiness_penalty_until = 0
        self.international_evacuation_result = None
        self.auto_skip_news = False
        self.decision_events_seen = set()
        self.events = []
        self.notifications = []
        self.pending_modal_events = []
        self.modal_resume_after = False
        self.time = TimeSystem()
        self.rng = random.Random()
        self.diplomacy = Diplomacy(self)
        self.ai = AISystem(self)
        self.event_system = EventSystem(self)

    def load_data(self, scenario_id="modern", build_provinces=True):
        with open(os.path.join(DATA_DIR, "scenarios.json"), "r", encoding="utf-8") as file:
            scenarios = json.load(file)
        if scenario_id not in scenarios:
            raise ValueError(f"Unknown scenario: {scenario_id}")
        scenario = scenarios[scenario_id]
        self.scenario_id = scenario_id
        self._technology_tree_cache.clear()
        self.scenario_name = scenario["name"]
        self.year = scenario["year"]
        self.scenario_outcome = None
        self.zombie_breach_ready_day = 0
        self.zombie_readiness_penalty_until = 0
        self.international_evacuation_result = None
        self.auto_skip_news = False
        self.decision_events_seen = set()
        self.map_revision += 1

        with open(os.path.join(DATA_DIR, "countries.json"), "r", encoding="utf-8") as file:
            country_definitions = json.load(file)
        custom_countries = {item["id"]: item for item in country_definitions}
        custom_names = {
            item["id"]: item["name"] for item in country_definitions
        }
        custom_by_iso = {iso: custom_countries[country_id]
                         for iso, country_id in ISO_ALIASES.items()
                         if country_id in custom_countries}
        map_path = os.path.join(DATA_DIR, "world_countries.geojson")
        with open(map_path, "r", encoding="utf-8") as file:
            features = json.load(file)["features"]
        native_country_names = {}
        for feature in features:
            properties = feature["properties"]
            iso = properties.get("ISO_A3")
            if not iso or iso == "-99":
                iso = properties.get("ADM0_A3")
            if not iso or iso == "-99":
                iso = re.sub(
                    r"[^a-z0-9]+", "-",
                    properties.get("ADMIN", "territory").lower(),
                ).strip("-")
            native_country_names.setdefault(
                ISO_ALIASES.get(iso, iso.lower()),
                properties.get("NAME_RU") or properties["ADMIN"],
            )

        self.countries = {}
        self.regions = []
        self.detailed_regions = []
        self._historical_region_grid = None
        self.provinces = []
        self.provinces_by_id = {}
        self.province_index = {}
        self.division_stacks = {}
        self.ships = {}
        self.ship_counter = 0
        self.construction_queues = {}
        self.sea_cells = {}
        self.sea_cell_neighbors = {}
        self.province_sea_cells = {}
        self.province_aliases = {}
        self.merged_province_segments = {}
        self.map_labels = {}
        self.cities = []
        self.city_provinces = set()
        self.cities_by_province = {}
        self.division_spawn_provinces = {}
        label_candidates = {}
        self.capital_provinces = {}
        self.province_neighbors = {}
        self.province_country_ids = set()
        self.capital_provinces = {}
        self.region_border_segments = {}
        self.province_border_segments = {}
        self.region_neighbors = {}
        self.country_neighbors = {}
        self.region_counts = {}
        self.province_counts = {}
        self.wars = {}
        self.war_counter = 0
        self._front_cache = {}
        for feature in features:
            properties = feature["properties"]
            iso = properties.get("ISO_A3")
            if not iso or iso == "-99":
                iso = properties.get("ADM0_A3")
            if not iso or iso == "-99":
                iso = re.sub(r"[^a-z0-9]+", "-", properties.get("ADMIN", "territory").lower()).strip("-")
            country_id = scenario.get("owner_overrides", {}).get(iso, ISO_ALIASES.get(iso, iso.lower()))
            custom = (
                custom_by_iso.get(iso)
                if scenario_id == "modern" or scenario.get("base_data") == "modern"
                else None
            )
            if country_id not in self.countries:
                data = dict(custom) if custom else self._country_defaults(country_id, properties)
                data["id"] = country_id
                data["name"] = scenario.get("country_names", {}).get(
                    country_id,
                    custom_names.get(country_id)
                    or native_country_names.get(country_id)
                    or data.get("name")
                    or properties.get("NAME_RU")
                    or properties["ADMIN"],
                )
                color = map_color(country_id)
                if scenario_id != "ww1":
                    color = COUNTRY_COLOR_OVERRIDES.get(country_id, color)
                data["color"] = list(color)
                if scenario_id != "modern" and country_id in scenario.get("country_stats", {}):
                    data.update(scenario["country_stats"][country_id])
                historical_color = scenario.get(
                    "country_colors", {}
                ).get(country_id)
                if historical_color is not None:
                    data["color"] = list(historical_color)
                self.countries[country_id] = Country(data)
            elif scenario_id != "modern":
                if country_id not in scenario.get("country_stats", {}):
                    self.countries[country_id].population += int(properties.get("POP_EST") or 0)

            geometry = feature.get("geometry")
            if not geometry:
                continue
            polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
            label = properties.get("LABEL_X"), properties.get("LABEL_Y")
            label_point = geo_to_map(label) if all(value is not None for value in label) else None
            if label_point:
                iso_owner = ISO_ALIASES.get(iso, iso.lower())
                area = sum(
                    abs(sum(
                        polygon[0][index][0] * polygon[0][(index + 1) % len(polygon[0])][1]
                        - polygon[0][(index + 1) % len(polygon[0])][0] * polygon[0][index][1]
                        for index in range(len(polygon[0]))
                    )) / 2
                    for polygon in polygons
                    if polygon and len(polygon[0]) > 2
                )
                candidate = (0 if iso_owner == country_id else 1, -area, label_point)
                previous = label_candidates.get(country_id)
                if previous is None or candidate[:2] < previous[:2]:
                    label_candidates[country_id] = candidate
            for index, polygon in enumerate(polygons):
                ring = polygon[0]
                points = [geo_to_map(point) for point in ring]
                if len(points) < 3:
                    continue
                region = Region({
                    "id": f"{country_id}_{index}",
                    "name": properties.get("NAME_RU") or properties["ADMIN"],
                    "owner": country_id,
                    "points": points,
                    "label_point": label_point if index == 0 else None,
                })
                self.regions.append(region)

        for country_id, country_data in scenario.get("special_countries", {}).items():
            if country_id in self.countries:
                raise ValueError(f"Special country ID already exists: {country_id}")
            data = dict(country_data)
            data["id"] = country_id
            self.countries[country_id] = Country(data)

        historical_map = scenario.get("historical_map")
        if not historical_map:
            detailed_path = os.path.join(DATA_DIR, "world_countries_50m.geojson")
            with open(detailed_path, "r", encoding="utf-8") as file:
                detailed_features = json.load(file)["features"]
            for feature in detailed_features:
                properties = feature["properties"]
                iso = properties.get("ISO_A3")
                if not iso or iso == "-99":
                    iso = properties.get("ADM0_A3")
                if not iso or iso == "-99":
                    iso = re.sub(r"[^a-z0-9]+", "-", properties.get("ADMIN", "territory").lower()).strip("-")
                country_id = scenario.get("owner_overrides", {}).get(iso, ISO_ALIASES.get(iso, iso.lower()))
                if country_id not in self.countries:
                    continue
                geometry = feature.get("geometry")
                if not geometry:
                    continue
                polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
                for index, polygon in enumerate(polygons):
                    points = [geo_to_map(point) for point in polygon[0]]
                    if len(points) >= 3:
                        render_points = simplify_polygon(points, 0.45)
                        self.detailed_regions.append(Region({
                            "id": f"{country_id}_detail_{index}",
                            "name": self.countries[country_id].name,
                            "owner": country_id,
                            "points": points,
                            "render_points": render_points,
                        }))

        historical_map_label_points = {}
        if historical_map:
            antarctica_regions = [
                region for region in self.regions if region.owner == "ata"
            ]
            antarctica_detailed_regions = [
                region for region in self.detailed_regions if region.owner == "ata"
            ]
            if not antarctica_detailed_regions:
                antarctica_detailed_regions = antarctica_regions
            with gzip.open(
                os.path.join(DATA_DIR, historical_map), "rt", encoding="utf-8"
            ) as file:
                historical_features = json.load(file)["features"]
            self.regions = []
            self.detailed_regions = []
            historical_owner_ids = set()
            for feature in historical_features:
                properties = feature["properties"]
                owner = properties["owner"]
                merged_danzig = (
                    self.scenario_id == "ww2" and owner == "danzig"
                )
                if merged_danzig:
                    owner = "poland"
                if owner not in self.countries:
                    raise ValueError(
                        f"Unknown historical map owner: {owner}"
                    )
                geometry = feature.get("geometry")
                if not geometry:
                    continue
                historical_owner_ids.add(owner)
                polygons = (
                    geometry["coordinates"]
                    if geometry["type"] == "MultiPolygon"
                    else [geometry["coordinates"]]
                )
                for index, polygon in enumerate(polygons):
                    points = [geo_to_map(point) for point in polygon[0]]
                    if len(points) < 3:
                        continue
                    region_id = (
                        f"{self.scenario_id}_{properties['gwcode']}_{index}"
                    )
                    name = "Gdańsk" if merged_danzig else properties["name"]
                    render_points = simplify_polygon(points, 0.45)
                    self.regions.append(Region({
                        "id": region_id,
                        "name": name,
                        "owner": owner,
                        "points": points,
                        "render_points": render_points,
                    }))
                    self.detailed_regions.append(Region({
                        "id": f"{region_id}_detail",
                        "name": name,
                        "owner": owner,
                        "points": points,
                        "render_points": render_points,
                    }))
                map_label = properties.get("map_label")
                if map_label and not merged_danzig:
                    historical_map_label_points[owner] = geo_to_map(map_label)
            self.regions.extend(antarctica_regions)
            self.detailed_regions.extend(antarctica_detailed_regions)
            if antarctica_regions:
                historical_owner_ids.add("ata")
            self.countries = {
                country_id: country
                for country_id, country in self.countries.items()
                if country_id in historical_owner_ids
            }

        for country_id, name in scenario.get("country_names", {}).items():
            if country_id in self.countries:
                self.countries[country_id].name = name
        ids = list(self.countries)
        self.map_labels = {
            country_id: {
                "name": self.countries[country_id].name,
                "point": candidate[2],
            }
            for country_id, candidate in label_candidates.items()
            if country_id in self.countries
        }
        for country_id, point in historical_map_label_points.items():
            if country_id in self.countries:
                self.map_labels[country_id] = {
                    "name": self.countries[country_id].name,
                    "point": point,
                }
        (
            self.region_neighbors,
            self.region_border_segments,
        ) = self._build_boundary_adjacency(self.regions, with_segments=True)
        self.regions_by_id = {region.id: region for region in self.regions}
        self.country_neighbors = {country_id: set() for country_id in self.countries}
        for region_id, neighbors in self.region_neighbors.items():
            region = self.regions_by_id[region_id]
            for neighbor_id in neighbors:
                neighbor = self.regions_by_id[neighbor_id]
                if region.owner != neighbor.owner:
                    self.country_neighbors[region.owner].add(neighbor.owner)

        if build_provinces:
            if historical_map:
                self._build_historical_region_grid()
            self._build_provinces(scenario)
            self._index_provinces()
            self._index_capitals()
            self._index_cities()
            self._build_sea_grid()
        for a in ids:
            for b in ids:
                if a != b:
                    self.countries[a].relations[b] = self.rng.randint(-20, 35)
        self._rebuild_territory_counts()
        self._refresh_country_neighbors()
        max_tax_rate = int(scenario.get("max_tax_rate", 30))
        for country in self.countries.values():
            country.tax_rate_cap = max_tax_rate
            country.tax_rate = min(country.tax_rate, max_tax_rate)

    def _build_provinces(self, scenario):
        map_path = os.path.join(DATA_DIR, "world_admin1_regions.json.gz")
        with gzip.open(map_path, "rt", encoding="utf-8") as file:
            features = json.load(file)["features"]
        used_ids = set()
        for feature in features:
            iso = feature.get("country_iso")
            if not iso:
                continue
            country_id = scenario.get(
                "owner_overrides", {}
            ).get(iso, ISO_ALIASES.get(iso, iso.lower()))
            province_owner_overrides = scenario.get(
                "province_owner_overrides", {}
            )
            country_id = province_owner_overrides.get(
                f"{iso}:{feature.get('id') or feature['name']}",
                province_owner_overrides.get(
                    str(feature.get("id") or feature["name"]), country_id
                ),
            )
            region_id = str(feature.get("id") or feature["name"]).strip()
            polygons = feature.get("polygons", [])
            if not polygons:
                continue
            points = polygons[0]
            label_point = (
                sum(point[0] for point in points) / len(points),
                sum(point[1] for point in points) / len(points),
            )
            if scenario.get("historical_map"):
                historical_owner = self._historical_owner_at(label_point)
                if historical_owner:
                    country_id = historical_owner
            if country_id not in self.countries:
                continue
            province_id = f"{country_id}_admin1_{region_id}"
            if province_id in used_ids:
                province_id = f"{province_id}_{len(used_ids)}"
            used_ids.add(province_id)
            name = feature.get("name") or feature.get("local_name") or region_id
            province = Region({
                "id": province_id,
                "unit_id": province_id,
                "name": name,
                "owner": country_id,
                "initial_owner": country_id,
                "points": points,
                "polygons": polygons,
                "label_point": label_point,
                "terrain": self._terrain_for_map_point(
                    label_point, feature.get("terrain")
                ),
            })
            self.provinces.append(province)
            self.provinces_by_id[province.id] = province

    @staticmethod
    def _terrain_for_map_point(point, terrain=None):
        if terrain in TERRAIN_NAMES:
            return terrain
        # Admin-region polygons have no elevation data, so use broad terrain belts.
        x, y = point
        longitude = x * 360 / 1280 - 180
        latitude = 90 - (y - 40) * 180 / 640
        for min_lon, min_lat, max_lon, max_lat in MOUNTAIN_ZONES:
            if min_lon <= longitude <= max_lon and min_lat <= latitude <= max_lat:
                return "mountains"
        for min_lon, min_lat, max_lon, max_lat in HILL_ZONES:
            if min_lon <= longitude <= max_lon and min_lat <= latitude <= max_lat:
                return "hills"
        return "plains"

    def _index_provinces(self):
        (
            self.province_neighbors,
            self.province_border_segments,
        ) = self._build_boundary_adjacency(
            self.provinces,
            with_segments=True,
            include_point_contacts=True,
        )
        self._connect_isolated_provinces()
        self._merge_small_provinces()

        self.province_index = {}
        bucket_size = self.province_bucket_size
        for province in self.provinces:
            left, top, right, bottom = province.bounds
            for bucket_x in range(
                math.floor(left / bucket_size),
                math.floor(right / bucket_size) + 1,
            ):
                for bucket_y in range(
                    math.floor(top / bucket_size),
                    math.floor(bottom / bucket_size) + 1,
                ):
                    self.province_index.setdefault(
                        (bucket_x, bucket_y), []
                    ).append(province)
        self.province_country_ids = {
            province.initial_owner for province in self.provinces
        }

    @staticmethod
    def _province_polygon_area(province):
        return sum(
            abs(sum(
                polygon[index][0]
                * polygon[(index + 1) % len(polygon)][1]
                - polygon[(index + 1) % len(polygon)][0]
                * polygon[index][1]
                for index in range(len(polygon))
            )) / 2
            for polygon in province.polygons
            if len(polygon) > 2
        )

    def _merge_small_provinces(self):
        areas = {
            province.id: self._province_polygon_area(province)
            for province in self.provinces
        }
        small_ids = sorted(
            (
                province.id for province in self.provinces
                if max(
                    province.bounds[2] - province.bounds[0],
                    province.bounds[3] - province.bounds[1],
                ) <= SMALL_PROVINCE_MAX_DIMENSION
            ),
            key=lambda province_id: (
                max(
                    self.provinces_by_id[province_id].bounds[2]
                    - self.provinces_by_id[province_id].bounds[0],
                    self.provinces_by_id[province_id].bounds[3]
                    - self.provinces_by_id[province_id].bounds[1],
                ),
                areas[province_id],
                province_id,
            ),
        )
        changed = False

        for province_id in small_ids:
            province = self.provinces_by_id.get(province_id)
            if not province or max(
                province.bounds[2] - province.bounds[0],
                province.bounds[3] - province.bounds[1],
            ) > SMALL_PROVINCE_MAX_DIMENSION:
                continue
            neighbors = [
                self.provinces_by_id[neighbor_id]
                for neighbor_id in self.province_neighbors.get(
                    province.id, ()
                )
                if neighbor_id in self.provinces_by_id
                and self.provinces_by_id[neighbor_id].initial_owner
                == province.initial_owner
            ]
            if not neighbors:
                continue
            target = max(
                neighbors,
                key=lambda neighbor: (
                    areas[neighbor.id], neighbor.id
                ),
            )

            internal_pair = tuple(sorted((province.id, target.id)))
            internal_segments = self.province_border_segments.pop(
                internal_pair, []
            )
            self.merged_province_segments.setdefault(
                target.id, []
            ).extend(
                self.merged_province_segments.pop(province.id, [])
            )
            self.merged_province_segments[target.id].extend(
                internal_segments
            )
            self._merge_province_neighbors(province.id, target.id)

            target.polygons.extend(province.polygons)
            target.render_polygons.extend(province.render_polygons)
            points = [
                point
                for polygon in target.polygons
                for point in polygon
            ]
            target.bounds = (
                min(point[0] for point in points),
                min(point[1] for point in points),
                max(point[0] for point in points),
                max(point[1] for point in points),
            )
            areas[target.id] += areas.pop(province.id)
            self.province_aliases[province.id] = target.id
            self.provinces_by_id.pop(province.id)
            changed = True

        if changed:
            self.provinces = [
                province for province in self.provinces
                if province.id in self.provinces_by_id
            ]
            for province_id in self.province_aliases:
                self.province_aliases[province_id] = (
                    self._resolve_province_alias(
                        self.province_aliases[province_id]
                    )
                )
        return changed

    def _merge_province_neighbors(self, source_id, target_id):
        source_neighbors = self.province_neighbors.pop(source_id, set())
        target_neighbors = self.province_neighbors[target_id]
        target_neighbors.discard(source_id)
        self.province_border_segments.pop(
            tuple(sorted((source_id, target_id))), None
        )
        for neighbor_id in source_neighbors:
            if neighbor_id == target_id:
                continue
            self.province_neighbors[neighbor_id].discard(source_id)
            self.province_neighbors[neighbor_id].add(target_id)
            target_neighbors.add(neighbor_id)
            source_pair = tuple(sorted((source_id, neighbor_id)))
            target_pair = tuple(sorted((target_id, neighbor_id)))
            segments = self.province_border_segments.pop(
                source_pair, []
            )
            if segments:
                self.province_border_segments.setdefault(
                    target_pair, []
                ).extend(segments)

    def _resolve_province_alias(self, province_id):
        while province_id in self.province_aliases:
            province_id = self.province_aliases[province_id]
        return province_id

    def _connect_isolated_provinces(self):
        max_internal_gap = 3.25
        vertices_by_province = {}
        provinces_by_owner = defaultdict(list)

        def connect(first_id, second_id, first_point, second_point):
            self.province_neighbors[first_id].add(second_id)
            self.province_neighbors[second_id].add(first_id)
            border_key = tuple(sorted((first_id, second_id)))
            self.province_border_segments.setdefault(
                border_key, []
            ).append((first_point, second_point))

        for province in self.provinces:
            provinces_by_owner[province.initial_owner].append(province)
            vertices = sorted({
                point
                for polygon in province.polygons
                for point in polygon
            })
            vertices_by_province[province.id] = vertices

        for owner_id, owned_provinces in provinces_by_owner.items():
            unseen = {province.id for province in owned_provinces}
            components = []
            while unseen:
                start = min(unseen)
                unseen.remove(start)
                component = {start}
                queue = [start]
                while queue:
                    current_id = queue.pop()
                    for neighbor_id in self.province_neighbors.get(
                        current_id, ()
                    ):
                        neighbor = self.provinces_by_id[neighbor_id]
                        if (
                            neighbor.initial_owner == owner_id
                            and neighbor_id in unseen
                        ):
                            unseen.remove(neighbor_id)
                            component.add(neighbor_id)
                            queue.append(neighbor_id)
                components.append(component)
            components.sort(key=lambda item: (-len(item), min(item)))
            if len(components) < 2:
                continue

            internal_vertex_buckets = defaultdict(list)
            for province in owned_provinces:
                for point in vertices_by_province[province.id]:
                    bucket = (
                        math.floor(point[0] / max_internal_gap),
                        math.floor(point[1] / max_internal_gap),
                    )
                    internal_vertex_buckets[bucket].append((province, point))
            linked_ids = set(components[0])

            for component in components[1:]:
                nearest = None
                for province_id in sorted(component):
                    for point in vertices_by_province[province_id]:
                        bucket = (
                            math.floor(point[0] / max_internal_gap),
                            math.floor(point[1] / max_internal_gap),
                        )
                        for bucket_x in range(bucket[0] - 1, bucket[0] + 2):
                            for bucket_y in range(bucket[1] - 1, bucket[1] + 2):
                                vertices = internal_vertex_buckets.get(
                                    (bucket_x, bucket_y), ()
                                )
                                for other, other_point in vertices:
                                    if other.id not in linked_ids:
                                        continue
                                    delta_x = point[0] - other_point[0]
                                    delta_y = point[1] - other_point[1]
                                    distance_squared = (
                                        delta_x * delta_x + delta_y * delta_y
                                    )
                                    candidate = (
                                        distance_squared,
                                        province_id,
                                        other.id,
                                        point,
                                        other_point,
                                    )
                                    if (
                                        distance_squared <= max_internal_gap ** 2
                                        and (nearest is None or candidate < nearest)
                                    ):
                                        nearest = candidate
                if nearest is None:
                    continue
                _, first_id, second_id, first_point, second_point = nearest
                connect(first_id, second_id, first_point, second_point)
                linked_ids.update(component)

            for province in owned_provinces:
                if self.province_neighbors[province.id]:
                    continue
                nearest = None
                for point in vertices_by_province[province.id]:
                    bucket = (
                        math.floor(point[0] / max_internal_gap),
                        math.floor(point[1] / max_internal_gap),
                    )
                    for bucket_x in range(bucket[0] - 1, bucket[0] + 2):
                        for bucket_y in range(bucket[1] - 1, bucket[1] + 2):
                            for other, other_point in internal_vertex_buckets.get(
                                (bucket_x, bucket_y), ()
                            ):
                                if other.id == province.id:
                                    continue
                                delta_x = point[0] - other_point[0]
                                delta_y = point[1] - other_point[1]
                                distance_squared = (
                                    delta_x * delta_x + delta_y * delta_y
                                )
                                candidate = (
                                    distance_squared,
                                    other.id,
                                    point,
                                    other_point,
                                )
                                if (
                                    distance_squared <= max_internal_gap ** 2
                                    and (nearest is None or candidate < nearest)
                                ):
                                    nearest = candidate
                if nearest is not None:
                    _, other_id, point, other_point = nearest
                    connect(province.id, other_id, point, other_point)

        max_border_gap = 0.15
        connected_borders = set()
        vertex_buckets = defaultdict(lambda: defaultdict(list))
        for province in self.provinces:
            neighboring_countries = self.country_neighbors.get(
                province.owner, set()
            )
            if not neighboring_countries:
                continue
            for point in vertices_by_province[province.id]:
                bucket = (
                    math.floor(point[0] / max_border_gap),
                    math.floor(point[1] / max_border_gap),
                )
                for bucket_x in range(bucket[0] - 1, bucket[0] + 2):
                    for bucket_y in range(bucket[1] - 1, bucket[1] + 2):
                        nearby_owners = vertex_buckets.get(
                            (bucket_x, bucket_y), {}
                        )
                        if not neighboring_countries.intersection(
                            nearby_owners
                        ):
                            continue
                        for owner_id, vertices in nearby_owners.items():
                            if (
                                owner_id == province.owner
                                or owner_id not in neighboring_countries
                            ):
                                continue
                            for other, other_point in vertices:
                                if (
                                    other.id in self.province_neighbors[province.id]
                                ):
                                    continue
                                delta_x = point[0] - other_point[0]
                                delta_y = point[1] - other_point[1]
                                if (
                                    delta_x * delta_x + delta_y * delta_y
                                    > max_border_gap ** 2
                                ):
                                    continue
                                border_key = tuple(
                                    sorted((province.id, other.id))
                                )
                                if border_key in connected_borders:
                                    continue
                                connected_borders.add(border_key)
                                self.province_neighbors[province.id].add(
                                    other.id
                                )
                                self.province_neighbors[other.id].add(
                                    province.id
                                )
                                self.province_border_segments.setdefault(
                                    border_key, []
                                ).append((point, other_point))
                vertex_buckets[bucket][province.owner].append(
                    (province, point)
                )

    def _index_capitals(self):
        self.capital_provinces = {}
        for country_id, coordinates in CAPITAL_COORDINATES.items():
            if country_id not in self.countries:
                continue
            province = self.get_province(geo_to_map(coordinates))
            if province and province.owner == country_id:
                self.capital_provinces[country_id] = province.id

    def _index_cities(self):
        self.cities = []
        self.city_provinces = set()
        self.cities_by_province = {}

        def add_city(name, point, province=None):
            province = province or self.get_province(point)
            if not province or province.id in self.city_provinces:
                return
            city = {
                "name": name or province.name,
                "province_id": province.id,
                "point": point,
            }
            self.city_provinces.add(province.id)
            self.cities_by_province[province.id] = city
            self.cities.append(city)

        for country_id, coordinates in CAPITAL_COORDINATES.items():
            province_id = self.capital_provinces.get(country_id)
            province = self.provinces_by_id.get(province_id)
            if province:
                add_city(
                    CAPITAL_CITY_NAMES.get(country_id, province.name),
                    geo_to_map(coordinates),
                    province,
                )
        for name, longitude, latitude in MAJOR_CITY_COORDINATES:
            point = geo_to_map((longitude, latitude))
            add_city(name, point)

        cities_by_owner = defaultdict(int)
        for city in self.cities:
            province = self.provinces_by_id[city["province_id"]]
            cities_by_owner[province.owner] += 1
        for country_id in self.countries:
            if cities_by_owner[country_id]:
                continue
            province = next(
                (
                    item for item in self.provinces
                    if item.owner == country_id
                ),
                None,
            )
            if province:
                add_city(
                    province.name, self._province_center(province), province
                )

    def is_city_province(self, province_id):
        return province_id in self.city_provinces

    def set_division_spawn_province(self, country_id, province_id):
        country = self.countries.get(country_id)
        province = self.provinces_by_id.get(province_id)
        if not country or not province or province.owner != country_id:
            return False, "Выберите город на своей территории"
        if province_id not in self.city_provinces:
            return False, "Место появления дивизий можно выбрать только в городе"
        self.division_spawn_provinces[country_id] = province_id
        city = self.cities_by_province[province_id]
        return True, f"Город появления дивизий: «{city['name']}»"

    @staticmethod
    def _build_boundary_adjacency(
        regions, with_segments=False, include_point_contacts=False
    ):
        edges = defaultdict(set)
        edge_segments = {}
        rounded_points = {}
        point_regions = defaultdict(set) if include_point_contacts else None
        for region in regions:
            for polygon in region.polygons:
                for first, second in zip(polygon, polygon[1:] + polygon[:1]):
                    start = rounded_points.get(first)
                    if start is None:
                        start = (round(first[0], 1), round(first[1], 1))
                        rounded_points[first] = start
                    end = rounded_points.get(second)
                    if end is None:
                        end = (round(second[0], 1), round(second[1], 1))
                        rounded_points[second] = end
                    if point_regions is not None:
                        point_regions[start].add(region.id)
                        point_regions[end].add(region.id)
                    if start != end:
                        edge_key = (
                            (start, end) if start < end else (end, start)
                        )
                        region_ids = edges[edge_key]
                        if (
                            with_segments and region.id not in region_ids and region_ids
                        ):
                            edge_segments.setdefault(
                                edge_key, (tuple(first), tuple(second))
                            )
                        region_ids.add(region.id)

        adjacency = {region.id: set() for region in regions}
        shared_segments = defaultdict(list)
        for edge_key, region_ids in edges.items():
            if len(region_ids) < 2:
                continue
            for region_id in region_ids:
                adjacency[region_id].update(region_ids - {region_id})
            for first_id, second_id in combinations(sorted(region_ids), 2):
                shared_segments[(first_id, second_id)].append(edge_segments[edge_key])
        if point_regions is not None:
            for point, region_ids in point_regions.items():
                for first_id, second_id in combinations(sorted(region_ids), 2):
                    if second_id in adjacency[first_id]:
                        continue
                    adjacency[first_id].add(second_id)
                    adjacency[second_id].add(first_id)
                    if with_segments:
                        shared_segments[(first_id, second_id)].append(
                            (point, point)
                        )
        return (adjacency, dict(shared_segments)) if with_segments else adjacency

    def _rebuild_territory_counts(self):
        self.region_counts = {country_id: 0 for country_id in self.countries}
        self.province_counts = {country_id: 0 for country_id in self.countries}
        for region in self.regions:
            if region.owner in self.region_counts:
                self.region_counts[region.owner] += 1
        for province in self.provinces:
            if province.owner in self.province_counts:
                self.province_counts[province.owner] += 1

    def _refresh_country_neighbors(self):
        self.country_neighbors = {country_id: set() for country_id in self.countries}
        for regions, adjacency in (
            (self.regions_by_id, self.region_neighbors),
            (self.provinces_by_id, self.province_neighbors),
        ):
            for region_id, neighbors in adjacency.items():
                region = regions.get(region_id)
                if not region:
                    continue
                for neighbor_id in neighbors:
                    neighbor = regions[neighbor_id]
                    if region.owner != neighbor.owner and region.owner in self.country_neighbors:
                        self.country_neighbors[region.owner].add(neighbor.owner)

    def visible_provinces(self, bounds):
        left, top, right, bottom = bounds
        bucket_size = self.province_bucket_size
        visible = {}
        for bucket_x in range(math.floor(left / bucket_size), math.floor(right / bucket_size) + 1):
            for bucket_y in range(math.floor(top / bucket_size), math.floor(bottom / bucket_size) + 1):
                for province in self.province_index.get((bucket_x, bucket_y), ()):
                    if province.id in visible:
                        continue
                    p_left, p_top, p_right, p_bottom = province.bounds
                    if (p_right >= left and p_left <= right
                            and p_bottom >= top and p_top <= bottom):
                        visible[province.id] = province
        return visible.values()

    @staticmethod
    def _country_defaults(country_id, properties):
        population = max(100000, int(properties.get("POP_EST") or 1000000))
        gdp = max(0, float(properties.get("GDP_MD") or 0))
        per_capita = gdp * 1000000 / population
        economy = max(1, min(10, int(per_capita / 6500) + 1))
        return {
            "id": country_id,
            "name": properties.get("NAME_RU") or properties.get("ADMIN", country_id),
            "color": list(map_color(country_id)),
            "population": population,
            "money": 1800 + economy * 470,
            "economy_level": economy,
            "stability": 62,
            "development": min(90, 25 + economy * 7),
            "difficulty": "Сложная" if economy < 4 else "Средняя",
            "strategy": "resource" if properties.get("CONTINENT") == "Africa" else (
                "industrial" if economy >= 7 else "balanced"
            ),
            "food": 58,
            "industry": min(100, 25 + economy * 7),
            "energy": 58,
            "military": min(90, 30 + economy * 5),
            "tax_rate": 12,
        }

    def new_game(self, player_id, scenario_id="modern"):
        self.load_data(scenario_id)
        scenario_settings = self._scenario_settings()
        selectable = scenario_settings.get("selectable_countries")
        if selectable and player_id not in selectable:
            raise ValueError(
                f"Country {player_id!r} cannot be selected in scenario {scenario_id!r}"
            )
        if player_id not in self.countries:
            raise ValueError(f"Unknown player country: {player_id}")
        self.player_id = player_id
        self.day = 0
        if "start_month" in scenario_settings:
            start_date = date(
                self.year,
                int(scenario_settings["start_month"]),
                int(scenario_settings.get("start_day", 1)),
            )
            self.day = (start_date - date(self.year, 1, 1)).days
        self.scenario_outcome = None
        self.zombie_breach_ready_day = 0
        self.zombie_readiness_penalty_until = 0
        self.international_evacuation_result = None
        self.auto_skip_news = False
        self.decision_events_seen = set()
        self.events = []
        self.notifications = []
        self.pending_modal_events = []
        self.modal_resume_after = False
        self.time.paused = False
        self.time.speed = 1
        if scenario_id == "zombie":
            for country in self.countries.values():
                country.ideology = "z_horde" if country.id == "zombies" else "z_emergency"
                country.ideology_upgrades.clear()
                country.techs.clear()
                country.political_policies.clear()
                country.emergency_measures.clear()
                country.active_upgrade = None
                country.active_political_course = None
                country.research_points = max(40, country.research_points)
                country.political_power = max(130, country.political_power)
                if country.id == "zombies":
                    country.political_power = max(200, country.political_power)
                title = (
                    "Коллективный разум" if country.id == "zombies"
                    else "Чрезвычайное правительство"
                )
                country.leadership_term = 1
                country.leader = f"{title} №1"
        self.countries[player_id].is_player = True
        if scenario_id == "zombie":
            self._seed_zombie_outbreaks()
        self._seed_initial_buildings()
        self._initialize_division_stacks()
        self.add_event(f"{self.countries[player_id].name} начинает кампанию: {self.scenario_name}.")
        if scenario_id == "zombie":
            defenders = [
                country_id for country_id in self.countries
                if country_id != "zombies"
            ]
            self._add_war(
                ["zombies"], defenders,
                {"type": "zombie_outbreak", "target": "zombies"},
            )
            self.add_event(
                "2031 год: всем странам объявлена чрезвычайная угроза заражения.",
                notify=True,
                consequences="Все государства объединились против заражённых орд.",
            )

    def _scenario_settings(self):
        with open(os.path.join(DATA_DIR, "scenarios.json"), "r", encoding="utf-8") as file:
            return json.load(file).get(self.scenario_id, {})

    def _seed_zombie_outbreaks(self):
        for country_ids in ZOMBIE_OUTBREAK_COUNTRIES_BY_CONTINENT.values():
            available_provinces = {
                country_id: [
                    province for province in self.provinces
                    if province.owner == country_id
                ]
                for country_id in country_ids
                if country_id != self.player_id
                and country_id in self.countries
                and not self.countries[country_id].is_defeated
            }
            outbreak_count = self.rng.randint(2, 3)
            for _ in range(outbreak_count):
                eligible_countries = [
                    country_id for country_id, provinces
                    in available_provinces.items() if provinces
                ]
                if not eligible_countries:
                    break
                country_id = self.rng.choice(eligible_countries)
                province = self.rng.choice(available_provinces[country_id])
                available_provinces[country_id].remove(province)
                self._set_region_owner(
                    province, "zombies", kind="province", occupied=False
                )

    def ideology_options_for(self, country_id):
        return ideology_options(self.scenario_id, country_id)

    def ideology_name_for(self, country_id):
        country = self.countries[country_id]
        options = self.ideology_options_for(country_id)
        ideology = options.get(country.ideology)
        if ideology:
            return ideology["name"]
        fallback_id = (
            "z_horde" if country_id == "zombies"
            else "z_emergency" if self.scenario_id == "zombie"
            else "democracy"
        )
        return options[fallback_id]["name"]

    def ideology_tree_for(self, country_id, ideology_id=None):
        country = self.countries[country_id]
        ideology_id = ideology_id or country.ideology
        if self.scenario_id == "zombie":
            return ideology_tree(ideology_id) or ()
        from .ideology import IDEOLOGY_TREES
        return IDEOLOGY_TREES[ideology_id]

    def emergency_measure_global_bonuses(self):
        bonuses = {}
        for country in self.countries.values():
            if country.id == "zombies" or country.is_defeated:
                continue
            for key, value in emergency_measure_bonuses(
                country.emergency_measures
            ).items():
                bonuses[key] = bonuses.get(key, 0) + value
        return bonuses

    def zombie_breach_interval(self):
        reduction = min(
            0.75,
            self.emergency_measure_global_bonuses().get(
                "sea_breach_reduction", 0
            ),
        )
        return math.ceil(30 / (1 - reduction))

    def technology_tree_for(self, country_id):
        if self.scenario_id != "ww2":
            tree_country_id = (
                country_id if self.scenario_id == "zombie" else "common"
            )
            cache_key = (self.scenario_id, tree_country_id)
            if cache_key not in self._technology_tree_cache:
                self._technology_tree_cache[cache_key] = (
                    national_foundation_tree(
                        technology_tree(self.scenario_id, country_id)
                    )
                )
            return self._technology_tree_cache[cache_key]
        country = self.countries.get(country_id)
        tree_country_id = (
            country.rebellion_origin if country and country.rebellion_origin
            else country_id
        )
        cache_key = (self.scenario_id, tree_country_id)
        if cache_key not in self._technology_tree_cache:
            country = self.countries.get(tree_country_id)
            country_name = country.name if country else country_id
            self._technology_tree_cache[cache_key] = (
                national_foundation_tree(
                    national_ww2_technology_tree(
                        tree_country_id, country_name
                    )
                )
            )
        return self._technology_tree_cache[cache_key]

    def political_courses_for(self, country_id=None):
        if country_id is None:
            return political_courses_for(self.scenario_id)
        country = self.countries.get(country_id)
        focus_country_id = (
            country.rebellion_origin if country and country.rebellion_origin
            else country_id
        )
        focus_country = self.countries.get(focus_country_id)
        return political_courses_for(
            self.scenario_id,
            focus_country_id,
            focus_country.name if focus_country else country_id,
        )

    def _update_zombie_scenario_outcome(self):
        if self.scenario_id != "zombie" or self.scenario_outcome:
            return self.scenario_outcome
        player = self.countries.get(self.player_id)
        zombies_remaining = self.province_count("zombies")
        total_provinces = max(1, len(self.provinces))
        if player and player.is_defeated:
            self.scenario_outcome = "player_defeat"
            message = f"Кампания завершена: {player.name} полностью захвачено."
        elif zombies_remaining == 0:
            self.scenario_outcome = "humans_win"
            message = "Человечество отбило заражённые территории и победило."
        elif zombies_remaining >= math.ceil(total_provinces * 0.75):
            self.scenario_outcome = "zombies_win"
            message = "Заражённые захватили 75% мира. Человечество проиграло."
        else:
            return None
        self.time.paused = True
        self.add_event(
            message, notify=True, consequences="Кампания остановлена."
        )
        return self.scenario_outcome

    def date_text(self):
        current = date(self.year, 1, 1) + timedelta(days=self.day)
        return current.strftime("%d.%m.%Y")

    def add_event(self, text, notify=True, modal=False, consequences=None):
        record = {"day": self.day, "year": self.year, "text": text}
        if consequences:
            record["consequences"] = consequences
        self.events.insert(0, record)
        self.events = self.events[:100]
        if notify:
            self.notifications.insert(0, {"text": text, "ttl": 8.0})
            self.notifications = self.notifications[:3]
        if notify and modal and not self.auto_skip_news:
            if not self.pending_modal_events:
                self.modal_resume_after = not self.time.paused
            self.pending_modal_events.append(dict(record))
            self.time.paused = True

    def acknowledge_modal_event(self):
        if not self.pending_modal_events:
            return False
        if self.pending_modal_events[0].get("decision_id"):
            return False
        self.pending_modal_events.pop(0)
        if not self.pending_modal_events:
            if self.modal_resume_after and not self.scenario_outcome:
                self.time.paused = False
            self.modal_resume_after = False
        return True

    def present_decision_event(self, event_id, country_id):
        if self.scenario_id != "zombie":
            return False
        event = DECISION_EVENTS_BY_ID.get(event_id)
        country = self.countries.get(country_id)
        if (
            not event or not country or country.is_defeated
            or event_id in self.decision_events_seen
            or self.pending_modal_events
        ):
            return False
        record = {
            "day": self.day,
            "year": self.year,
            "text": event["title"],
            "description": event["description"],
            "decision_id": event_id,
            "country_id": country_id,
            "choices": event["choices"],
        }
        self.events.insert(0, dict(record))
        self.events = self.events[:100]
        self.notifications.insert(
            0, {"text": event["title"], "ttl": 8.0}
        )
        self.notifications = self.notifications[:3]
        if not self.pending_modal_events:
            self.modal_resume_after = not self.time.paused
        self.pending_modal_events.append(record)
        self.decision_events_seen.add(event_id)
        self.time.paused = True
        return True

    def resolve_decision_event(self, choice_index):
        if not self.pending_modal_events:
            return False, "Нет события, ожидающего решения"
        event = self.pending_modal_events[0]
        event_id = event.get("decision_id")
        if not event_id:
            return False, "Текущее событие не содержит выбора"
        choices = event.get("choices", ())
        if (
            not isinstance(choice_index, int)
            or isinstance(choice_index, bool)
            or not 0 <= choice_index < len(choices)
        ):
            return False, "Неизвестный вариант решения"
        choice = choices[choice_index]
        country_id = event["country_id"]
        details = self._apply_decision_effects(
            country_id, choice.get("effects", {})
        )
        risk = choice.get("risk")
        risk_text = ""
        if risk and self.rng.random() < risk["chance"]:
            details.extend(
                self._apply_decision_effects(
                    country_id, risk.get("effects", {})
                )
            )
            risk_text = f" Риск реализовался: {risk['consequence']}"
        elif risk:
            risk_text = " Риск не реализовался."
        country = self.countries[country_id]
        detail_text = " ".join(details)
        result = (
            f"Мировое решение — {event['text']}: {choice['name']}. "
            f"{country.name}: {choice['consequence']} "
            f"{detail_text}{risk_text}"
        ).strip()
        self.add_event(result, notify=True)
        self.pending_modal_events.pop(0)
        if not self.pending_modal_events:
            if self.modal_resume_after and not self.scenario_outcome:
                self.time.paused = False
            self.modal_resume_after = False
        self._update_zombie_scenario_outcome()
        return True, result

    def _apply_decision_effects(self, country_id, effects):
        country = self.countries[country_id]
        details = []
        bounds = {
            "population": (100_000, None),
            "stability": (0, 100),
            "unrest": (0, 100),
            "political_power": (0, None),
            "research_points": (0, None),
            "army_size": (1000, None),
            "army_readiness": (0, 100),
            "food": (0, 100),
            "energy": (0, 100),
            "industry": (0, 100),
            "development": (0, 100),
        }
        supported_effects = set(bounds) | {
            "money", "army_growth", "military_strength", "unrest_growth",
            "global_military_strength", "lose_regions", "infect_regions",
        }
        unknown_effects = set(effects) - supported_effects
        if unknown_effects:
            raise ValueError(
                "Unknown decision effects: "
                + ", ".join(sorted(unknown_effects))
            )
        for attribute, amount in effects.items():
            if attribute in bounds:
                minimum, maximum = bounds[attribute]
                value = max(minimum, getattr(country, attribute) + amount)
                if maximum is not None:
                    value = min(maximum, value)
                setattr(country, attribute, value)
            elif attribute == "money":
                country.money = max(0, country.money + amount)
            elif attribute == "army_growth":
                country.army_size = max(
                    1000, round(country.army_size * (1 + amount))
                )
            elif attribute in ("military_strength", "unrest_growth"):
                low = -0.75 if attribute == "military_strength" else -1.0
                country.decision_modifiers[attribute] = max(
                    low,
                    min(
                        2.0,
                        country.decision_modifiers.get(attribute, 0) + amount,
                    ),
                )
            elif attribute == "global_military_strength":
                for survivor in self.countries.values():
                    if survivor.id != "zombies" and not survivor.is_defeated:
                        survivor.decision_modifiers["military_strength"] = min(
                            2.0,
                            survivor.decision_modifiers.get(
                                "military_strength", 0
                            ) + amount,
                        )
            elif attribute == "lose_regions":
                details.extend(self._lose_decision_regions(country_id, amount))
            elif attribute == "infect_regions":
                details.extend(self._infect_decision_regions(amount))
        return details

    def _lose_decision_regions(self, country_id, amount):
        provinces = [
            province for province in self.provinces
            if province.owner == country_id
        ]
        if len(provinces) <= 1:
            return [f"{self.countries[country_id].name} не потеряло регионы."]
        exposed = [
            province for province in provinces
            if any(
                self.provinces_by_id[neighbor_id].owner == "zombies"
                for neighbor_id in self.province_neighbors.get(province.id, ())
            )
        ]
        choices = exposed or provinces
        count = min(max(0, int(amount)), len(provinces) - 1)
        lost = self.rng.sample(choices, min(count, len(choices)))
        if len(lost) < count:
            remaining = [province for province in provinces if province not in lost]
            lost.extend(self.rng.sample(remaining, count - len(lost)))
        for province in lost:
            self._set_region_owner(
                province, "zombies", kind="province", occupied=False
            )
        if lost:
            self._update_zombie_scenario_outcome()
            return [
                f"Заражённым досталось {len(lost)} регионов государства "
                f"{self.countries[country_id].name}."
            ]
        return []

    def _infect_decision_regions(self, amount):
        countries = [
            country for country in self.countries.values()
            if country.id != "zombies" and not country.is_defeated
            and self.province_count(country.id) > 1
        ]
        infected = []
        for country in self.rng.sample(
            countries, min(max(0, int(amount)), len(countries))
        ):
            provinces = [
                province for province in self.provinces
                if province.owner == country.id
            ]
            province = self.rng.choice(provinces)
            self._set_region_owner(
                province, "zombies", kind="province", occupied=False
            )
            country.unrest = min(100, country.unrest + 4)
            country.stability = max(0, country.stability - 2)
            infected.append(f"{province.name} ({country.name})")
        if infected:
            self._update_zombie_scenario_outcome()
            return ["Заражение в регионах: " + ", ".join(infected) + "."]
        return []

    def update(self, dt):
        for notification in self.notifications:
            notification["ttl"] -= dt
        self.notifications = [n for n in self.notifications if n["ttl"] > 0]

    def advance_day(self):
        player = self.countries.get(self.player_id)
        if self.scenario_outcome or (player and player.is_defeated):
            self.time.paused = True
            return
        self.day += 1
        days_in_year = (date(self.year, 12, 31) - date(self.year, 1, 1)).days + 1
        if self.day >= days_in_year:
            self.day -= days_in_year
            self.year += 1
        self._advance_construction()
        for country in list(self.countries.values()):
            if country.is_defeated:
                continue
            for partner_id, until in list(country.pacts.items()):
                if self.absolute_day() >= until:
                    del country.pacts[partner_id]
            for partner_id, treaty in list(country.treaties.items()):
                expires = treaty.get("expires")
                if expires is not None and self.absolute_day() >= expires:
                    del country.treaties[partner_id]
            country.advance_day(
                self.rng, self.province_count(country.id),
                len(self.wars_for(country.id)),
                zombie_scenario=self.scenario_id == "zombie",
            )
            self._produce_military_components(country)
            self._advance_division_training(country)
            self._advance_upgrade(country)
            self._advance_political_course(country)
        self._advance_division_supply()
        for country in self.countries.values():
            if not country.is_defeated:
                self._replenish_divisions(country.id)
        self._process_rebellions()
        if self.pending_modal_events:
            return
        self.event_system.try_random_event()
        if self.pending_modal_events:
            return
        self.ai.update()
        self._process_division_orders()
        self._process_ship_orders()
        self._process_general_orders()
        self._update_zombie_scenario_outcome()
        if self.pending_modal_events:
            return
        absolute_day = self.absolute_day()
        for country in self.countries.values():
            for target, until in list(country.truce_until.items()):
                if absolute_day >= until:
                    del country.truce_until[target]

    def _process_rebellions(self):
        absolute_day = self.absolute_day()
        for country in list(self.countries.values()):
            active_course = country.active_political_course
            active_definition = (
                COURSES_BY_ID.get(active_course.get("id"))
                if active_course else None
            )
            if (
                (self.scenario_id == "zombie" and country.id == "zombies")
                or country.is_defeated
                or (
                    active_definition
                    and active_definition.get("start_rebellion")
                )
                or (country.wars and self.scenario_id != "zombie")
                or absolute_day < country.rebellion_cooldown_until
                or country.unrest < 72
                or country.stability > 48
                or country.government_support > 42
                or self.territory_count(country.id) < 2
            ):
                continue
            rebellion_effects = technology_bonuses(country.techs)
            suppression = rebellion_effects.get("rebel_suppression", 0)
            if country.ideology == "democracy":
                suppression *= 0.25
            chance = min(
                0.05,
                (0.001 + (country.unrest - 72) * 0.00045)
                * (1 + rebellion_effects.get("rebel_support", 0))
                * max(0.05, 1 - suppression),
            )
            if self.rng.random() >= chance:
                continue

            success, _ = self._create_rebellion(country)
            if success:
                break

    def _create_rebellion(
        self, country, player_controlled=False, rebel_ideology="democracy"
    ):
        if (
            country.is_defeated
            or self.territory_count(country.id) < 2
            or (player_controlled and country.wars)
        ):
            return False, "Для восстания нужно две территории и отсутствие войны"

        provinces = [
            province for province in self.provinces
            if province.owner == country.id
        ]
        if not provinces:
            provinces = [
                region for region in self.regions if region.owner == country.id
            ]
            kind = "region"
        else:
            kind = "province"
        if len(provinces) < 2:
            return False, "Недостаточно территории для восстания"

        if player_controlled:
            away_from_capital = [
                province for province in provinces
                if province.id != self.capital_provinces.get(country.id)
            ]
            provinces = away_from_capital or provinces
        province = self.rng.choice(provinces)
        rebellion_effects = technology_bonuses(country.techs)
        rebel_support = rebellion_effects.get("rebel_support", 0)
        rebel_population = max(
            150_000,
            int(country.population * 0.06 * (1 + rebel_support)),
        )
        rebel_funds = max(700, country.money * 0.08)
        rebel_army = max(
            5000,
            int(country.army_size * 0.45 + country.population * 0.001),
        )
        rebel_army = int(
            rebel_army * (1 + rebellion_effects.get("rebel_strength", 0))
        )
        if self.scenario_id == "zombie":
            rebel_army = max(2500, int(rebel_army * 0.5))
        rebel_id = f"rebels_{country.id}_{self.day}"
        suffix = 2
        while rebel_id in self.countries:
            rebel_id = f"rebels_{country.id}_{self.day}_{suffix}"
            suffix += 1
        rebel = Country({
            "id": rebel_id,
            "name": f"Повстанцы — {country.name}",
            "color": [184, 67, 59],
            "population": rebel_population,
            "money": rebel_funds,
            "economy_level": 1,
            "stability": 35,
            "development": 25,
            "difficulty": "Сложная",
            "strategy": "expansion",
            "food": 45,
            "industry": 25,
            "energy": 35,
            "military": 48,
            "army_size": rebel_army,
            "army_readiness": 88,
            "government_support": 35,
            "war_support": 85,
            "unrest": 10,
            "ideology": (
                "z_emergency" if self.scenario_id == "zombie"
                else rebel_ideology if player_controlled
                else "democracy"
            ),
            "rebellion_origin": country.id,
        })
        country.population = max(100_000, country.population - rebel_population)
        country.money = max(0, country.money - rebel_funds)
        country.stability = max(0, country.stability - 8)
        country.government_support = max(0, country.government_support - 10)
        country.rebellion_cooldown_until = self.absolute_day() + 240
        self.countries[rebel_id] = rebel
        self.region_counts[rebel_id] = 0
        self.province_counts[rebel_id] = 0
        for other_id, other in self.countries.items():
            if other_id == rebel_id:
                continue
            relation = -100 if other_id == country.id else 0
            rebel.relations[other_id] = relation
            other.relations[rebel_id] = relation

        self._set_region_owner(province, rebel_id, kind, occupied=False)
        extra_territories = max(
            0, int(rebellion_effects.get("rebel_territories", 0))
        )
        adjacency = (
            self.province_neighbors if kind == "province"
            else self.region_neighbors
        )
        current_ids = {province.id}
        country_division_provinces = {
            stack.get("province_id")
            for stack in self.division_stacks.values()
            if stack.get("country_id") == country.id
        }
        for _ in range(extra_territories):
            frontier_ids = {
                neighbor_id
                for current_id in current_ids
                for neighbor_id in adjacency.get(current_id, ())
            }
            candidates = [
                candidate_id for candidate_id in frontier_ids
                if (
                    candidate_id in self.provinces_by_id
                    if kind == "province"
                    else candidate_id in self.regions_by_id
                )
                and (
                    self.provinces_by_id[candidate_id].owner == country.id
                    if kind == "province"
                    else self.regions_by_id[candidate_id].owner == country.id
                )
                and candidate_id != self.capital_provinces.get(country.id)
                and candidate_id not in country_division_provinces
            ]
            if not candidates:
                break
            candidate_id = self.rng.choice(candidates)
            candidate = (
                self.provinces_by_id[candidate_id]
                if kind == "province"
                else self.regions_by_id[candidate_id]
            )
            self._set_region_owner(
                candidate, rebel_id, kind, occupied=False
            )
            current_ids.add(candidate_id)
        if player_controlled:
            for division_id, stack in list(self.division_stacks.items()):
                if (
                    stack.get("country_id") == country.id
                    and stack.get("province_id") == province.id
                ):
                    retreat = self._find_division_retreat(
                        division_id, province.id
                    )
                    if retreat:
                        stack["province_id"] = retreat.id
                        stack["target_id"] = None
                        stack["entrenchment"] = 0.0
                        stack["move_cooldown"] = 0
                    else:
                        del self.division_stacks[division_id]
            rebel.division_counter = 1
            division_id = f"{rebel_id}:division:1"
            self.division_stacks[division_id] = {
                "country_id": rebel_id,
                "province_id": province.id,
                "target_id": None,
                "unit_type": "infantry",
                "health": 100.0,
                "strength": 100.0,
                "retreats": 0,
                "supply": 100.0,
                "in_supply": True,
                "entrenchment": 0.0,
                "move_cooldown": 0,
                "out_of_supply_days": 0,
                "components": dict(
                    DIVISION_TEMPLATES["infantry"]["components"]
                ),
            }
        war = self._add_war(
            [rebel_id] if player_controlled else [country.id],
            [country.id] if player_controlled else [rebel_id],
            {"type": "rebellion", "target": rebel_id},
        )
        if self.scenario_id == "zombie":
            self._join_zombie_outbreak(rebel)
        self.capital_provinces[rebel_id] = province.id
        if player_controlled:
            country.is_player = False
            rebel.is_player = True
            self.player_id = rebel_id
            self.time.paused = True
        message = (
            f"Восстание в государстве {country.name}: "
            f"повстанцы захватили регион «{province.name}»."
        )
        if player_controlled:
            message += " Теперь вы командуете повстанцами."
        self.add_event(
            message,
            notify=player_controlled or self.player_id in war.attackers,
            modal=player_controlled,
        )
        self._update_zombie_scenario_outcome()
        return True, message

    def _join_zombie_outbreak(self, country):
        outbreak = next(
            (
                war for war in self.active_wars()
                if war.objective.get("type") == "zombie_outbreak"
            ),
            None,
        )
        if not outbreak or country.id in outbreak.attackers + outbreak.defenders:
            return
        outbreak.defenders.append(country.id)
        outbreak.started_territories[country.id] = max(
            1, self.territory_count(country.id)
        )
        country.wars.add("zombies")
        zombies = self.countries["zombies"]
        zombies.wars.add(country.id)
        country.relations["zombies"] = -100
        zombies.relations[country.id] = -100
        outbreak.last_progress_day = self.absolute_day()
        self.map_revision += 1

    def absolute_day(self):
        return date(self.year, 1, 1).toordinal() + self.day

    def is_winter(self):
        current_date = date(self.year, 1, 1) + timedelta(days=self.day)
        return current_date.month in (12, 1, 2)

    def get_region(self, point, detailed=False):
        x, y = point
        regions = self.detailed_regions if detailed and self.detailed_regions else self.regions
        for region in reversed(regions):
            if point_in_polygon(x, y, region.points):
                return region
        return None

    def _build_historical_region_grid(self):
        size = HISTORICAL_REGION_BUCKET_SIZE
        grid = defaultdict(list)
        for region in self.regions:
            left, top, right, bottom = region.bounds
            for bucket_x in range(math.floor(left / size), math.floor(right / size) + 1):
                for bucket_y in range(math.floor(top / size), math.floor(bottom / size) + 1):
                    grid[(bucket_x, bucket_y)].append(region)
        self._historical_region_grid = {
            key: tuple(regions) for key, regions in grid.items()
        }

    def _historical_owner_at(self, point):
        x, y = point
        if self._historical_region_grid is None:
            regions = self.regions
        else:
            bucket = (
                math.floor(x / HISTORICAL_REGION_BUCKET_SIZE),
                math.floor(y / HISTORICAL_REGION_BUCKET_SIZE),
            )
            regions = self._historical_region_grid.get(bucket, ())
        for region in reversed(regions):
            left, top, right, bottom = region.bounds
            if (
                left <= x <= right and top <= y <= bottom
                and point_in_polygon(x, y, region.points)
            ):
                return region.owner
        return None

    def get_province(self, point):
        x, y = point
        bucket = (
            math.floor(x / self.province_bucket_size),
            math.floor(y / self.province_bucket_size),
        )
        for province in reversed(self.province_index.get(bucket, ())):
            left, top, right, bottom = province.bounds
            if left <= x <= right and top <= y <= bottom:
                if any(point_in_polygon(x, y, polygon) for polygon in province.polygons):
                    return province
        return None

    @staticmethod
    def sea_cell_id(column, row):
        return f"sea_{column}_{row}"

    def sea_cell_at(self, point):
        x, y = point
        if not (0 <= x < 1280 and 40 <= y < 680):
            return None
        column = int(x // SEA_CELL_SIZE)
        row = int((y - 40) // SEA_CELL_SIZE)
        cell_id = self.sea_cell_id(column, row)
        return self.sea_cells.get(cell_id)

    def _build_sea_grid(self):
        candidate_cells = {}
        for row in range(SEA_GRID_ROWS):
            center_y = 40 + row * SEA_CELL_SIZE + SEA_CELL_SIZE / 2
            for column in range(SEA_GRID_COLUMNS):
                center_x = column * SEA_CELL_SIZE + SEA_CELL_SIZE / 2
                center = (center_x, center_y)
                if self.get_province(center):
                    continue
                cell_id = self.sea_cell_id(column, row)
                candidate_cells[cell_id] = {
                    "id": cell_id,
                    "column": column,
                    "row": row,
                    "center": center,
                }

        directions = (
            (1, 0), (-1, 0), (0, 1), (0, -1),
            (1, 1), (1, -1), (-1, 1), (-1, -1),
        )
        candidate_neighbors = {
            cell_id: set() for cell_id in candidate_cells
        }
        for cell_id, cell in candidate_cells.items():
            column, row = cell["column"], cell["row"]
            center_x, center_y = cell["center"]
            for delta_column, delta_row in directions:
                neighbor_row = row + delta_row
                if not 0 <= neighbor_row < SEA_GRID_ROWS:
                    continue
                neighbor_column = (
                    column + delta_column
                ) % SEA_GRID_COLUMNS
                neighbor_id = self.sea_cell_id(
                    neighbor_column, neighbor_row
                )
                if neighbor_id not in candidate_cells:
                    continue
                neighbor_center = candidate_cells[neighbor_id]["center"]
                neighbor_x = neighbor_center[0]
                if column == 0 and delta_column == -1:
                    neighbor_x -= 1280
                elif (
                    column == SEA_GRID_COLUMNS - 1
                    and delta_column == 1
                ):
                    neighbor_x += 1280
                if delta_column == 0 or delta_row == 0:
                    candidate_neighbors[cell_id].add(neighbor_id)
                    continue
                connected_over_water = all(
                    not self.get_province((
                        center_x + (neighbor_x - center_x) * fraction,
                        center_y + (
                            neighbor_center[1] - center_y
                        ) * fraction,
                    ))
                    for fraction in (0.25, 0.5, 0.75)
                )
                if connected_over_water:
                    candidate_neighbors[cell_id].add(neighbor_id)

        for cell_id, cell in candidate_cells.items():
            column, row = cell["column"], cell["row"]
            for delta_column, delta_row in (
                (2, 0), (-2, 0), (0, 2), (0, -2)
            ):
                neighbor_row = row + delta_row
                if not 0 <= neighbor_row < SEA_GRID_ROWS:
                    continue
                neighbor_column = (
                    column + delta_column
                ) % SEA_GRID_COLUMNS
                middle_column = (
                    column + delta_column // 2
                ) % SEA_GRID_COLUMNS
                middle_row = row + delta_row // 2
                neighbor_id = self.sea_cell_id(
                    neighbor_column, neighbor_row
                )
                middle_id = self.sea_cell_id(middle_column, middle_row)
                if (
                    neighbor_id in candidate_cells
                    and middle_id not in candidate_cells
                ):
                    # A single land tile may represent a narrow navigable strait.
                    candidate_neighbors[cell_id].add(neighbor_id)

        for side_a, side_b in SEA_PASSAGES:
            passage_cells = []
            for coordinates in (side_a, side_b):
                point = geo_to_map(coordinates)
                nearest_id = min(
                    candidate_cells,
                    key=lambda cell_id: math.dist(
                        candidate_cells[cell_id]["center"], point
                    ),
                )
                passage_cells.append(nearest_id)
            cell_a, cell_b = passage_cells
            if cell_a != cell_b:
                candidate_neighbors[cell_a].add(cell_b)
                candidate_neighbors[cell_b].add(cell_a)

        edge_cells = [
            cell_id for cell_id, cell in candidate_cells.items()
            if (
                cell["column"] in (0, SEA_GRID_COLUMNS - 1)
                or cell["row"] in (0, SEA_GRID_ROWS - 1)
            )
        ]
        reachable = set(edge_cells)
        queue = list(edge_cells)
        for cell_id in queue:
            for neighbor_id in candidate_neighbors[cell_id]:
                if neighbor_id not in reachable:
                    reachable.add(neighbor_id)
                    queue.append(neighbor_id)

        self.sea_cells = {
            cell_id: cell
            for cell_id, cell in candidate_cells.items()
            if cell_id in reachable
        }
        self.sea_cell_neighbors = {
            cell_id: candidate_neighbors[cell_id] & reachable
            for cell_id in self.sea_cells
        }
        self.province_sea_cells = {}
        coast_radius = SEA_CELL_SIZE
        coast_directions = tuple(
            (
                math.cos(math.tau * index / 32) * coast_radius,
                math.sin(math.tau * index / 32) * coast_radius,
            )
            for index in range(32)
        )
        for cell_id, cell in self.sea_cells.items():
            center_x, center_y = cell["center"]
            for delta_x, delta_y in coast_directions:
                province = self.get_province(
                    (center_x + delta_x, center_y + delta_y)
                )
                if province:
                    self.province_sea_cells.setdefault(
                        province.id, set()
                    ).add(cell_id)

    def province_count(self, country_id):
        if self.province_counts:
            return self.province_counts.get(country_id, 0)
        return sum(province.owner == country_id for province in self.provinces)

    def territory_count(self, country_id):
        count = self.province_count(country_id)
        if country_id in self.province_country_ids or count:
            return count
        if self.region_counts:
            return self.region_counts.get(country_id, 0)
        return sum(region.owner == country_id for region in self.regions)

    def alliance_partner(self, country_id):
        country = self.countries.get(country_id)
        if not country or not country.alliance or country.is_defeated:
            return None
        partner = self.countries.get(country.alliance)
        if (
            not partner or partner.id == country.id or partner.is_defeated
            or partner.alliance != country.id
        ):
            return None
        return partner

    def _normalize_alliances(self):
        for country in self.countries.values():
            if country.alliance:
                partner = self.countries.get(country.alliance)
                if (
                    not partner or partner.id == country.id or partner.is_defeated
                    or country.is_defeated or partner.alliance != country.id
                ):
                    country.alliance = None
            for partner_id, treaty in list(country.treaties.items()):
                partner = self.countries.get(partner_id)
                if (
                    treaty.get("type") == "alliance"
                    and (
                        not partner or country.alliance != partner_id
                        or partner.alliance != country.id
                    )
                ):
                    del country.treaties[partner_id]

    def _set_region_owner(
        self, region, owner_id, kind=None, occupied=None, update_neighbors=True
    ):
        previous = region.owner
        if previous != owner_id:
            counts = self.province_counts if kind == "province" else self.region_counts
            if kind in ("province", "region") and counts:
                counts[previous] = max(0, counts.get(previous, 0) - 1)
                counts[owner_id] = counts.get(owner_id, 0) + 1
            if kind == "province":
                self.province_country_ids.update((previous, owner_id))
                self._adjust_building_effects(previous, region, -1)
                region.building_damage = min(
                    80, region.building_damage + 12
                )
                previous_orders = self.construction_queues.get(previous, [])
                self.construction_queues[previous] = [
                    order for order in previous_orders
                    if order.get("province_id") != region.id
                ]
                if not self.construction_queues[previous]:
                    self.construction_queues.pop(previous, None)
            region.owner = owner_id
            if kind == "province":
                self._adjust_building_effects(owner_id, region, 1)
            self.map_revision += 1
            self._front_cache.clear()
            if update_neighbors:
                self._refresh_country_neighbors()
        if occupied is not None and region.occupied != occupied:
            region.occupied = occupied
            self.map_revision += 1

    def active_wars(self):
        return [war for war in self.wars.values() if war.status == "active"]

    def wars_for(self, country_id):
        return [war for war in self.active_wars() if war.side(country_id)]

    def war_between(self, first_id, second_id):
        for war in self.active_wars():
            if first_id in war.attackers and second_id in war.defenders:
                return war
            if second_id in war.attackers and first_id in war.defenders:
                return war
        return None

    def offer_peace(self, proposer_id, recipient_id, terms="status_quo"):
        war = self.war_between(proposer_id, recipient_id)
        if not war:
            return False, "Активная война между государствами не найдена"
        if war.objective.get("type") == "zombie_outbreak":
            return False, "Перемирие с заражёнными в этом сценарии невозможно"
        if terms not in {"status_quo", "transfer", "reparations", "capitulation"}:
            return False, "Неизвестные условия мирного предложения"
        if war.peace_offer:
            return False, "Сначала ответьте на действующее предложение мира"
        last_offer_day = war.peace_offer_days.get(proposer_id)
        if last_offer_day is None and not war.peace_offer_days:
            last_offer_day = war.last_peace_offer_day
        if last_offer_day is not None:
            days_since_offer = self.absolute_day() - last_offer_day
            if days_since_offer < 30:
                return False, (
                    "Новое предложение мира можно отправить через "
                    f"{30 - days_since_offer} игровых дней"
                )
        if terms == "capitulation" and not self.can_capitulate(war, proposer_id):
            return False, "Требовать капитуляцию может только побеждающая сторона"

        war.last_peace_offer_day = self.absolute_day()
        war.peace_offer_days[proposer_id] = self.absolute_day()
        war.peace_offer = {
            "proposer": proposer_id,
            "recipient": recipient_id,
            "terms": terms,
            "proposed_day": self.absolute_day(),
        }
        term_names = {
            "status_quo": "перемирие без изменения границ",
            "transfer": "сохранение занятых территорий",
            "reparations": "выплата компенсации",
            "capitulation": "капитуляция",
        }
        proposer = self.countries[proposer_id]
        recipient = self.countries[recipient_id]
        message = (
            f"{proposer.name} предлагает государству {recipient.name}: "
            f"{term_names[terms]}."
        )
        self.add_event(
            message,
            notify=self.player_id in (proposer_id, recipient_id),
            modal=self.player_id in (proposer_id, recipient_id),
        )
        return True, "Предложение мира отправлено; война продолжается до ответа"

    def respond_peace_offer(self, war_id, responder_id, accept):
        war = self.wars.get(war_id)
        offer = war.peace_offer if war and war.status == "active" else None
        if not offer:
            return False, "Действующего предложения мира нет"
        if offer["recipient"] != responder_id:
            return False, "Ответить на это предложение может только его адресат"
        if accept:
            return self.settle_war(
                offer["proposer"], offer["recipient"], offer["terms"]
            )

        war.peace_offer = None
        proposer = self.countries[offer["proposer"]]
        responder = self.countries[responder_id]
        self.add_event(
            f"{responder.name} отклоняет предложение мира от {proposer.name}.",
            notify=self.player_id in (offer["proposer"], responder_id),
            modal=self.player_id in (offer["proposer"], responder_id),
        )
        return True, "Предложение отклонено; война продолжается"

    def withdraw_peace_offer(self, war_id, proposer_id):
        war = self.wars.get(war_id)
        offer = war.peace_offer if war and war.status == "active" else None
        if not offer or offer["proposer"] != proposer_id:
            return False, "Нет вашего действующего предложения мира"
        war.peace_offer = None
        self.add_event(
            f"{self.countries[proposer_id].name} отзывает предложение о мире.",
            notify=self.player_id == proposer_id,
        )
        return True, "Предложение отозвано"

    def respond_ai_peace_offer(self, war):
        if not war or war.status != "active" or not war.peace_offer:
            return False, "Действующего предложения мира нет"
        if war.objective.get("type") == "zombie_outbreak":
            return False, "Перемирие с заражёнными в этом сценарии невозможно"
        offer = war.peace_offer
        responder_id = offer["recipient"]
        if responder_id == self.player_id:
            return False, "На предложение игрока должен ответить игрок"

        winners, losers = self._winning_sides(war)
        recipient = self.countries[responder_id]
        terms = offer["terms"]
        if terms == "capitulation":
            accept = (
                responder_id in losers
                and self.can_capitulate(war, offer["proposer"])
            )
        elif responder_id in winners:
            accept = (
                terms in {"transfer", "reparations"}
                or recipient.war_exhaustion >= 75
                or (
                    recipient.war_exhaustion >= 55
                    and recipient.war_support <= 25
                )
            )
        else:
            accept = (
                self.territory_count(responder_id) == 0
                or recipient.war_exhaustion >= 80
                or (
                    terms == "status_quo"
                    and recipient.war_exhaustion >= 55
                    and recipient.war_support <= 25
                )
            )
        return self.respond_peace_offer(war.id, responder_id, accept)

    def propose_ai_peace(self, war):
        if not war or war.status != "active" or war.peace_offer:
            return False, "Предложение мира уже существует"
        if war.objective.get("type") == "zombie_outbreak":
            return False, "Заражённым нельзя предложить мир в этом сценарии"
        winners, losers = self._winning_sides(war)
        if self.player_id not in winners:
            return False, "ИИ пока не предлагает мир игроку"
        losing_ai = [
            country_id for country_id in losers
            if country_id != self.player_id
        ]
        if not losing_ai:
            return False, "На проигрывающей стороне нет государства ИИ"
        proposer_id = max(
            losing_ai,
            key=lambda item: (
                self.countries[item].war_exhaustion
                + max(0, 100 - self.countries[item].war_support) * 0.6
            ),
        )
        if (
            self.countries[proposer_id].war_exhaustion < 65
            and self.countries[proposer_id].war_support > 20
        ):
            return False, "ИИ пока готов продолжать войну"
        return self.offer_peace(proposer_id, self.player_id, "status_quo")

    def _eligible_ally(self, country_id, enemy_ids):
        country = self.countries[country_id]
        if country.is_defeated:
            return None
        ally = self.alliance_partner(country_id)
        if not ally or ally.id in enemy_ids:
            return None
        if ally.is_defeated or ally.wars:
            return None
        if any(enemy in ally.truce_until for enemy in enemy_ids):
            return None
        return ally.id

    def _add_war(self, attackers, defenders, objective):
        self.war_counter += 1
        war_id = f"war-{self.absolute_day()}-{self.war_counter}"
        war = War(war_id, attackers, defenders, objective, self.absolute_day())
        war.started_territories = {
            country_id: max(
                1, self.territory_count(country_id)
            )
            for country_id in attackers + defenders
        }
        self.wars[war_id] = war
        for attacker_id in war.attackers:
            attacker = self.countries[attacker_id]
            attacker.wars.update(war.defenders)
        for defender_id in war.defenders:
            defender = self.countries[defender_id]
            defender.wars.update(war.attackers)
        for attacker_id in war.attackers:
            for defender_id in war.defenders:
                self.countries[attacker_id].relations[defender_id] = -100
                self.countries[defender_id].relations[attacker_id] = -100
        self.map_revision += 1
        return war

    def declare_war(self, attacker_id, defender_id):
        attacker = self.countries.get(attacker_id)
        defender = self.countries.get(defender_id)
        if not attacker or not defender:
            return False, "Неизвестное государство"
        if attacker_id == defender_id:
            return False, "Нельзя объявить войну самому себе"
        if attacker.is_defeated or defender.is_defeated:
            return False, "Поверженное государство больше не участвует в конфликтах"
        if self.war_between(attacker_id, defender_id):
            return False, "Война уже объявлена"
        if (
            self.alliance_partner(attacker_id) == defender
            or self.alliance_partner(defender_id) == attacker
        ):
            return False, "Нельзя атаковать союзника: сначала расторгните союз"
        if defender_id in attacker.truce_until:
            until = attacker.truce_until[defender_id] - self.absolute_day()
            return False, f"Действует перемирие до дня {until}"
        if (
            attacker.pacts.get(defender_id, 0) > self.absolute_day()
            or defender.pacts.get(attacker_id, 0) > self.absolute_day()
        ):
            return False, "Действует политический пакт о ненападении"

        attackers = [attacker_id]
        attacker_ally = self._eligible_ally(attacker_id, {defender_id})
        if attacker_ally:
            attackers.append(attacker_ally)
        defenders = [defender_id]
        defender_ally = self._eligible_ally(defender_id, set(attackers))
        if defender_ally:
            defenders.append(defender_ally)

        war = self._add_war(attackers, defenders, {"type": "conquest", "target": defender_id})
        attacker.was_aggressor = True
        participants = ", ".join(self.countries[item].name for item in attackers + defenders)
        if defender_id == self.player_id:
            message = (
                f"Внимание: {attacker.name} объявляет войну вашему государству."
            )
        elif attacker_id == self.player_id:
            message = f"Ваше государство объявляет войну государству {defender.name}."
        elif self.player_id in war.attackers + war.defenders:
            message = (
                f"Ваше государство вступает в войну: {attacker.name} "
                f"против {defender.name}."
            )
        else:
            message = (
                f"{attacker.name} объявляет войну государству {defender.name}."
            )
        self.add_event(
            f"{message} В конфликт вступают: {participants}.",
            notify=self.player_id in war.attackers + war.defenders,
            modal=self.player_id in war.attackers + war.defenders,
        )
        return True, "Конфликт начат с участием доступных союзников"

    def _front_regions(self, attacker_ids, defender_ids):
        cache_key = (
            self.map_revision,
            tuple(sorted(attacker_ids)),
            tuple(sorted(defender_ids)),
        )
        cached = self._front_cache.get(cache_key)
        if cached is not None:
            return cached
        if self.provinces:
            fronts = [
                province for province in self.provinces
                if province.owner in defender_ids
                and any(
                    self.provinces_by_id[neighbor_id].owner in attacker_ids
                    for neighbor_id in self.province_neighbors.get(province.id, ())
                )
            ]
            if "zombies" in attacker_ids:
                exposed = {
                    neighbor_id
                    for province in self.provinces
                    if province.owner in attacker_ids
                    for neighbor_id in self.province_neighbors.get(province.id, ())
                }
                breach = {
                    next_id
                    for exposed_id in exposed
                    for next_id in self.province_neighbors.get(exposed_id, ())
                    if self.provinces_by_id[next_id].owner in defender_ids
                }
                water_gap = 14
                bucket_size = self.province_bucket_size
                defender_set = set(defender_ids)
                for infected in self.provinces:
                    if infected.owner not in attacker_ids:
                        continue
                    left, top, right, bottom = infected.bounds
                    nearby = {}
                    for bucket_x in range(
                        math.floor((left - water_gap) / bucket_size),
                        math.floor((right + water_gap) / bucket_size) + 1,
                    ):
                        for bucket_y in range(
                            math.floor((top - water_gap) / bucket_size),
                            math.floor((bottom + water_gap) / bucket_size) + 1,
                        ):
                            for province in self.province_index.get(
                                (bucket_x, bucket_y), ()
                            ):
                                if province.owner in defender_set:
                                    nearby[province.id] = province
                    for province in nearby.values():
                        p_left, p_top, p_right, p_bottom = province.bounds
                        dx = max(0, left - p_right, p_left - right)
                        dy = max(0, top - p_bottom, p_top - bottom)
                        if dx * dx + dy * dy <= water_gap * water_gap:
                            breach.add(province.id)
                front_ids = {province.id for province in fronts}
                fronts.extend(
                    self.provinces_by_id[province_id]
                    for province_id in breach - front_ids
                )
            if fronts:
                result = (tuple(fronts), "province")
                self._front_cache[cache_key] = result
                return result

        if any(self.province_count(country_id) for country_id in defender_ids):
            result = ((), "province")
            self._front_cache[cache_key] = result
            return result

        fronts = [
            region for region in self.regions
            if region.owner in defender_ids
            and any(
                self.regions_by_id[neighbor_id].owner in attacker_ids
                for neighbor_id in self.region_neighbors.get(region.id, ())
            )
        ]
        result = (tuple(fronts), "region")
        self._front_cache[cache_key] = result
        return result

    def can_attack(self, attacker_id, defender_id):
        war = self.war_between(attacker_id, defender_id)
        if not war:
            return False
        defending_side = war.enemies(attacker_id)
        fronts, _ = self._front_regions([attacker_id], defending_side)
        return any(region.owner == defender_id for region in fronts)

    def recruit_general(self, country_id):
        country = self.countries.get(country_id)
        if not country:
            return False, "Неизвестное государство"
        if country.is_defeated:
            return False, "Поверженное государство не может нанимать генералов"
        if len(country.generals) >= GENERAL_LIMIT:
            return False, f"Нельзя нанять больше {GENERAL_LIMIT} генералов"
        if country.money < GENERAL_COST_MONEY:
            return False, f"Для найма генерала нужно ${GENERAL_COST_MONEY}"
        if country.political_power < GENERAL_COST_POLITICAL_POWER:
            return False, (
                "Для найма генерала нужно "
                f"{GENERAL_COST_POLITICAL_POWER} политической силы"
            )

        existing_ids = {general["id"] for general in country.generals}
        number = next(
            index for index in range(1, GENERAL_LIMIT + 1)
            if f"general_{index}" not in existing_ids
        )
        general = {
            "id": f"general_{number}",
            "name": f"Генерал {number}",
            "target_id": None,
        }
        country.money -= GENERAL_COST_MONEY
        country.political_power -= GENERAL_COST_POLITICAL_POWER
        country.generals.append(general)
        return True, (
            f"{general['name']} нанят за ${GENERAL_COST_MONEY} и "
            f"{GENERAL_COST_POLITICAL_POWER} политической силы. "
            f"Армия разделена между {len(country.generals)} генералами."
        )

    def dismiss_general(self, country_id, general_id):
        country = self.countries.get(country_id)
        if not country:
            return False, "Неизвестное государство"
        general = next(
            (
                item for item in country.generals
                if item["id"] == general_id
            ),
            None,
        )
        if not general:
            return False, "Генерал не найден"

        self._clear_general_division_orders(general)
        country.generals.remove(general)
        if country.generals:
            result = (
                f"Армия перераспределена между {len(country.generals)} "
                "генералами."
            )
        else:
            result = "Армия больше не закреплена за генералами."
        return True, (
            f"{general['name']} расформирован без возврата стоимости найма. "
            f"{result}"
        )

    def assign_general_target(self, country_id, general_id, target_id):
        country = self.countries.get(country_id)
        target = self.countries.get(target_id)
        if not country or not target:
            return False, "Неизвестное государство"
        if country.is_defeated:
            return False, "Поверженное государство не может отдавать приказы"
        if target_id == country_id:
            return False, "Нельзя назначить собственную страну целью"
        if target.is_defeated:
            return False, "Нельзя назначить целью поверженное государство"
        general = next(
            (
                item for item in country.generals
                if item["id"] == general_id
            ),
            None,
        )
        if not general:
            return False, "Генерал не найден"
        if any(
            item["id"] != general_id and item.get("target_id") == target_id
            for item in country.generals
        ):
            return False, "Другой генерал уже назначен против этой страны"

        if general.get("target_id") != target_id:
            self._clear_general_division_orders(general)
        general["target_id"] = target_id
        return True, f"{general['name']} назначен против государства {target.name}"

    def assign_general_divisions(self, country_id, general_id, division_ids):
        country = self.countries.get(country_id)
        if not country:
            return False, "Неизвестное государство"
        if country.is_defeated:
            return False, "Поверженное государство не может отдавать приказы"
        general = next(
            (item for item in country.generals if item["id"] == general_id),
            None,
        )
        if not general:
            return False, "Генерал не найден"
        try:
            selected_ids = list(dict.fromkeys(division_ids))
        except TypeError:
            return False, "Список дивизий задан неверно"
        if any(
            self.division_stacks.get(division_id, {}).get("country_id")
            != country_id
            for division_id in selected_ids
        ):
            return False, "Выбраны дивизии, которые не принадлежат стране"
        if any(
            other["id"] != general_id
            and set(other.get("division_ids") or ()) & set(selected_ids)
            for other in country.generals
        ):
            return False, "Эти дивизии уже назначены другому генералу"

        previous_ids = set(general.get("division_ids") or ())
        selected_set = set(selected_ids)
        for division_id in previous_ids - selected_set:
            stack = self.division_stacks.get(division_id)
            if stack and stack.get("general_id") == general_id:
                stack["target_id"] = None
                stack.pop("general_id", None)
                stack.pop("general_unreachable_target", None)
                stack.pop("general_route_revision", None)
        general["division_ids"] = selected_ids
        return True, f"Дивизий назначено генералу: {len(selected_ids)}"

    def general_for_target(self, country_id, target_id):
        country = self.countries.get(country_id)
        if not country:
            return None
        return next(
            (
                general for general in country.generals
                if general.get("target_id") == target_id
            ),
            None,
        )

    def general_army_share(self, country_id):
        country = self.countries.get(country_id)
        if not country or not country.generals:
            return 1.0
        return 1.0 / len(country.generals)

    def _clear_general_division_orders(self, general):
        general_id = general.get("id")
        for division_id in general.get("division_ids") or ():
            stack = self.division_stacks.get(division_id)
            if stack and stack.get("general_id") == general_id:
                stack["target_id"] = None
                stack.pop("general_id", None)

    def _process_general_division_orders(self, country, general, target, war):
        division_ids = []
        for division_id in general.get("division_ids") or ():
            stack = self.division_stacks.get(division_id)
            if stack and stack.get("country_id") == country.id:
                division_ids.append(division_id)
            elif stack and stack.get("general_id") == general["id"]:
                stack["target_id"] = None
                stack.pop("general_id", None)
        general["division_ids"] = division_ids
        if not division_ids:
            return

        fronts, kind = self._front_regions(
            [country.id], war.enemies(country.id)
        )
        fronts = [
            province for province in fronts
            if province.owner == target.id
        ]
        if kind != "province" or not fronts:
            self._clear_general_division_orders(general)
            return
        focus = self._prioritize_front_target(
            fronts,
            "province",
            war,
            [target.id],
            target_country_id=target.id,
        )
        candidate_targets = [focus] + [
            province for province in fronts if province.id != focus.id
        ]
        for division_id in division_ids:
            stack = self.division_stacks.get(division_id)
            if not stack:
                continue
            if (
                stack.get("general_id") == general["id"]
                and stack.get("general_unreachable_target") == target.id
                and stack.get("general_route_revision") == self.map_revision
            ):
                continue
            current_target = self.provinces_by_id.get(stack.get("target_id"))
            if current_target and current_target.owner == target.id:
                stack["general_id"] = general["id"]
                continue
            if stack.get("general_id") == general["id"]:
                stack["target_id"] = None
            stack["general_id"] = general["id"]
            for province in candidate_targets:
                success, _ = self.order_divisions(
                    country.id, province.id, [division_id]
                )
                if success:
                    stack.pop("general_unreachable_target", None)
                    stack.pop("general_route_revision", None)
                    break
            else:
                stack["general_unreachable_target"] = target.id
                stack["general_route_revision"] = self.map_revision

    def _process_general_orders(self):
        player = self.countries.get(self.player_id)
        if not player or player.is_defeated or not player.generals:
            return

        for general in player.generals:
            target_id = general.get("target_id")
            target = self.countries.get(target_id)
            if not target or target.is_defeated:
                self._clear_general_division_orders(general)
                continue
            war = self.war_between(player.id, target_id)
            if not war:
                self._clear_general_division_orders(general)
                continue
            if not self.can_attack(player.id, target_id):
                self._clear_general_division_orders(general)
                continue
            if general.get("division_ids") is not None:
                self._process_general_division_orders(
                    player, general, target, war
                )
                continue
            self.resolve_conflict(
                player.id,
                target_id,
                cooldown_days=7,
                general_id=general["id"],
            )

    def division_count(self, country_id):
        land_divisions = sum(
            stack.get("country_id") == country_id
            for stack in self.division_stacks.values()
        )
        embarked_divisions = sum(
            len(ship.get("cargo", {}))
            for ship in self.ships.values()
            if ship.get("country_id") == country_id
        )
        return land_divisions + embarked_divisions

    def division_stats(self, division_id):
        stack = self.division_stacks.get(division_id)
        if not stack:
            return None
        unit_type = stack.get("unit_type", "infantry")
        template = DIVISION_TEMPLATES.get(unit_type, DIVISION_TEMPLATES["infantry"])
        country = self.countries.get(stack.get("country_id"))
        components = stack.get("components", template["components"])
        requirements = template["components"]
        component_ratios = [
            min(1.0, components.get(component, 0) / amount)
            for component, amount in requirements.items()
            if amount > 0
        ]
        equipment_ratio = min(component_ratios, default=1.0)
        max_health = self._division_max_health(stack)
        health = max(
            0.0,
            min(
                max_health,
                float(stack.get("health", stack.get("strength", max_health))),
            ),
        )
        condition = min(1.0, health / max_health) * equipment_ratio
        supply = max(0.0, min(100.0, stack.get("supply", 100.0)))
        supplied = stack.get("in_supply", True)
        supply_factor = 1.0 if supplied else 0.85
        entrenchment = max(
            0.0,
            min(MAX_ENTRENCHMENT, stack.get("entrenchment", 0.0)),
        )
        tech_bonuses = (
            division_technology_bonuses(
                country.techs,
                unit_type,
                self.technology_tree_for(country.id),
            )
            if country else {"attack": 0.0, "defense": 0.0}
        )
        global_attack = (
            technology_bonuses(country.techs).get("division_attack", 0)
            if country else 0
        )
        global_defense = (
            technology_bonuses(country.techs).get("division_defense", 0)
            if country else 0
        )
        model = self._division_model(country, unit_type) if country else None
        name = (
            f"{model} — дивизия"
            if model else template["name"]
        )
        return {
            "id": division_id,
            "country_id": stack.get("country_id"),
            "province_id": stack.get("province_id"),
            "unit_type": unit_type,
            "name": name,
            "model": model,
            "attack": (
                (template["attack"] + tech_bonuses["attack"])
                * (1 + global_attack)
                * condition * supply_factor
            ),
            "defense": (
                (template["defense"] + tech_bonuses["defense"])
                * (1 + global_defense)
                * condition * supply_factor * (1 + entrenchment)
            ),
            "strength": health,
            "health": health,
            "max_health": max_health,
            "equipment": equipment_ratio * 100,
            "supply": supply,
            "in_supply": supplied,
            "entrenchment": entrenchment,
            "components": dict(components),
            "required_components": dict(requirements),
        }

    def _division_max_health(self, stack):
        unit_type = stack.get("unit_type", "infantry")
        country = self.countries.get(stack.get("country_id"))
        unit_bonuses = (
            division_technology_bonuses(
                country.techs,
                unit_type,
                self.technology_tree_for(country.id),
            )
            if country else {}
        )
        return 100.0 * max(0.25, 1 + unit_bonuses.get("health", 0))

    @staticmethod
    def _set_division_health(stack, health):
        value = max(0.0, float(health))
        stack["health"] = value
        stack["strength"] = value

    def _division_model(self, country, unit_type):
        if not country:
            return None
        model = None
        for node in self.technology_tree_for(country.id):
            if (
                node["id"] in country.techs
                and unit_type in node.get("unit_models", {})
            ):
                model = node["unit_models"][unit_type]
        return model

    def _division_type_unlocked(self, country, unit_type):
        if unit_type not in DIVISION_TEMPLATES or not country:
            return False
        if unit_type != "armor":
            return True
        if self.scenario_id == "ww2":
            return any(
                node.get("unlock_unit") == "armor"
                and node["id"] in country.techs
                for node in self.technology_tree_for(country.id)
            )
        if self.scenario_id == "zombie":
            return False
        return any(
            node.get("unlock_unit") == "armor"
            and node["id"] in country.techs
            for node in self.technology_tree_for(country.id)
        )

    def division_model_name(self, country_id, unit_type):
        country = self.countries.get(country_id)
        model = self._division_model(country, unit_type)
        if model:
            return model
        return DIVISION_TEMPLATES.get(
            unit_type, DIVISION_TEMPLATES["infantry"]
        )["name"]

    def _initialize_division_stacks(self):
        self.division_stacks = {}
        provinces_by_owner = {}
        for province in self.provinces:
            provinces_by_owner.setdefault(province.owner, []).append(province)
        for country_id, country in self.countries.items():
            owned = provinces_by_owner.get(country_id, [])
            if not owned:
                continue
            province_id = self.capital_provinces.get(country_id)
            province = self.provinces_by_id.get(province_id)
            if not province or province.owner != country_id:
                province = owned[0]
            locations = [province]
            remaining = [item for item in owned if item.id != province.id]
            zombie_horde = (
                self.scenario_id == "zombie" and country_id == "zombies"
            )
            division_total = min(
                len(owned),
                max(1, round(country.military / 10))
                * (
                    ZOMBIE_STARTING_DIVISION_MULTIPLIER
                    if zombie_horde else 1
                ),
            )
            while remaining and len(locations) < division_total:
                def distance_from_armies(candidate):
                    center = self._province_center(candidate)
                    return min(
                        (center[0] - self._province_center(placed)[0]) ** 2
                        + (center[1] - self._province_center(placed)[1]) ** 2
                        for placed in locations
                    )

                next_province = max(
                    remaining,
                    key=lambda item: (distance_from_armies(item), item.id),
                )
                locations.append(next_province)
                remaining.remove(next_province)
            for index, location in enumerate(locations, start=1):
                division_id = f"{country_id}:division:{index}"
                self.division_stacks[division_id] = {
                    "country_id": country_id,
                    "province_id": location.id,
                    "target_id": None,
                    "unit_type": "infantry",
                    "health": 100.0,
                    "strength": 100.0,
                    "retreats": 0,
                    "supply": 100.0,
                    "in_supply": True,
                    "entrenchment": 0.0,
                    "move_cooldown": 0,
                    "out_of_supply_days": 0,
                    "components": dict(
                        DIVISION_TEMPLATES["infantry"]["components"]
                    ),
                }
                country.division_counter = max(country.division_counter, index)

    @staticmethod
    def _province_center(province):
        if province.label_point:
            return province.label_point
        return (
            (province.bounds[0] + province.bounds[2]) / 2,
            (province.bounds[1] + province.bounds[3]) / 2,
        )

    def division_ids_at(self, country_id, province_id):
        return [
            division_id
            for division_id, stack in self.division_stacks.items()
            if stack.get("country_id") == country_id
            and stack.get("province_id") == province_id
        ]

    def _seed_initial_buildings(self):
        provinces_by_owner = defaultdict(list)
        for province in self.provinces:
            provinces_by_owner[province.owner].append(province)
        for country in self.countries.values():
            provinces = sorted(
                provinces_by_owner.get(country.id, ()),
                key=lambda province: province.id,
            )
            if not provinces:
                continue
            coastal = [
                province for province in provinces
                if self.province_sea_cells.get(province.id)
            ]
            if coastal:
                coastal[0].buildings["port"] = 1
            targets = {
                "civil_factory": max(1, round(country.industry / 30)),
                "military_factory": max(0, round(country.industry / 60)),
                "infrastructure": max(1, round(country.development / 35)),
                "farm": max(1, round(country.farms / 18)),
                "power_plant": max(1, round(country.power_plants / 12)),
            }
            city_provinces = self._city_provinces_for_country(country.id)
            for kind, count in targets.items():
                for index in range(count):
                    province = (
                        city_provinces[index % len(city_provinces)]
                        if kind in ("civil_factory", "military_factory")
                        and city_provinces
                        else provinces[index % len(provinces)]
                    )
                    province.buildings[kind] = (
                        province.buildings.get(kind, 0) + 1
                    )
        self._refresh_building_effects()

    def _city_provinces_for_country(self, country_id):
        return [
            province for province in self.provinces
            if province.owner == country_id
            and province.id in self.city_provinces
        ]

    def _move_factories_to_city_provinces(self, country_id, factories):
        cities = self._city_provinces_for_country(country_id)
        if not cities:
            return
        country = self.countries.get(country_id)
        factory_limit = FACTORY_LIMIT_PER_PROVINCE + max(
            0,
            int(
                technology_bonuses(country.techs).get(
                    "factory_capacity", 0
                )
            ) if country else 0,
        )
        for kind, count, source_center in factories:
            for _ in range(count):
                eligible = [
                    province for province in cities
                    if sum(
                        province.buildings.get(factory_kind, 0)
                        for factory_kind in (
                            "civil_factory", "military_factory"
                        )
                    ) < factory_limit
                ] or cities
                destination = min(
                    eligible,
                    key=lambda province: (
                        sum(
                            province.buildings.get(factory_kind, 0)
                            for factory_kind in (
                                "civil_factory", "military_factory"
                            )
                        ),
                        math.dist(
                            source_center, self._province_center(province)
                        ),
                        province.id,
                    ),
                )
                destination.buildings[kind] = (
                    destination.buildings.get(kind, 0) + 1
                )

    def _restore_buildings(self, saved_buildings=None):
        if saved_buildings is None:
            self._seed_initial_buildings()
            return
        for province in self.provinces:
            province.buildings = {}
            province.building_damage = 0
        for saved_id, state in saved_buildings.items():
            province_id = self._resolve_province_alias(saved_id)
            province = self.provinces_by_id.get(province_id)
            if not province or not isinstance(state, dict):
                continue
            province.buildings = {
                kind: max(0, int(count))
                for kind, count in state.get("buildings", {}).items()
                if kind in BUILDING_TYPES and int(count) > 0
            }
            province.building_damage = max(
                0, min(80, int(state.get("damage", 0)))
            )
        displaced_factories = defaultdict(list)
        for province in self.provinces:
            if province.id in self.city_provinces:
                continue
            for kind in ("civil_factory", "military_factory"):
                count = province.buildings.pop(kind, 0)
                if count:
                    displaced_factories[province.owner].append((
                        kind, count, self._province_center(province)
                    ))
        for country_id, factories in displaced_factories.items():
            self._move_factories_to_city_provinces(country_id, factories)
        self._refresh_building_effects()

    def _refresh_building_effects(self):
        effects = {country_id: {} for country_id in self.countries}
        for province in self.provinces:
            country_effects = effects.get(province.owner)
            if country_effects is None:
                continue
            country = self.countries[province.owner]
            for stat, value in self._province_building_effects(
                province, country
            ).items():
                country_effects[stat] = country_effects.get(stat, 0) + value
        for country_id, country in self.countries.items():
            country.building_effects = effects[country_id]

    def _building_technology_multiplier(self, country, kind):
        if kind in ("civil_factory", "military_factory"):
            bonus = technology_bonuses(country.techs).get(
                "factory_output", 0
            )
            return 1 + max(-0.5, min(0.5, bonus))
        return 1

    def _province_building_effects(self, province, country):
        effects = {}
        integrity = 1 - province.building_damage / 100
        for kind, count in province.buildings.items():
            definition = BUILDING_TYPES.get(kind)
            if not definition:
                continue
            effective_count = (
                count * integrity
                * self._building_technology_multiplier(country, kind)
            )
            for stat in ("industry", "development", "farms", "power_plants"):
                if stat in definition:
                    effects[stat] = (
                        effects.get(stat, 0)
                        + effective_count * definition[stat]
                    )
            if definition.get("factory"):
                factory_key = (
                    "civil_factories"
                    if kind == "civil_factory"
                    else "military_factories"
                )
                effects[factory_key] = (
                    effects.get(factory_key, 0) + effective_count
                )
            if definition.get("port"):
                effects["port_income"] = (
                    effects.get("port_income", 0) + effective_count * 0.6
                )
        return effects

    def _adjust_building_effects(self, country_id, province, multiplier):
        country = self.countries.get(country_id)
        if not country:
            return
        for stat, amount in self._province_building_effects(
            province, country
        ).items():
            value = max(
                0, country.building_effects.get(stat, 0) + amount * multiplier
            )
            if value:
                country.building_effects[stat] = value
            else:
                country.building_effects.pop(stat, None)

    def queue_building(self, country_id, province_id, kind):
        country = self.countries.get(country_id)
        province = self.provinces_by_id.get(province_id)
        definition = BUILDING_TYPES.get(kind)
        if not country or country.is_defeated:
            return False, "Государство не может начать строительство"
        if not province or province.owner != country_id:
            return False, "Выберите свою провинцию на карте"
        if not definition:
            return False, "Тип постройки не найден"
        if definition.get("factory") and province_id not in self.city_provinces:
            return False, "Заводы можно строить только в городе"
        queued_same_type = any(
            order.get("province_id") == province_id
            and order.get("kind") == kind
            for order in self.construction_queues.get(country_id, ())
        )
        if (
            kind in ("port", "shipyard")
            and (province.buildings.get(kind, 0) or queued_same_type)
        ):
            return False, f"В провинции уже есть: {definition['name']}"
        if kind in ("port", "shipyard") and not self.province_sea_cells.get(
            province_id
        ):
            return False, "Порт и верфь можно строить только на побережье"
        if kind == "shipyard" and not (
            province.buildings.get("port", 0)
            or any(
                order.get("province_id") == province_id
                and order.get("kind") == "port"
                for order in self.construction_queues.get(country_id, ())
            )
        ):
            return False, "Сначала постройте порт в этой провинции"
        orders = self.construction_queues.setdefault(country_id, [])
        city_queue_size = sum(
            order.get("province_id") == province_id for order in orders
        )
        if city_queue_size >= 12:
            return False, "Очередь строительства этого города заполнена"
        if definition.get("factory"):
            factories = sum(
                province.buildings.get(factory_kind, 0)
                for factory_kind, factory_definition in BUILDING_TYPES.items()
                if factory_definition.get("factory")
            )
            queued_factories = sum(
                1 for order in orders
                if order.get("province_id") == province_id
                and BUILDING_TYPES.get(order.get("kind"), {}).get("factory")
            )
            factory_limit = (
                FACTORY_LIMIT_PER_PROVINCE
                + max(
                    0,
                    int(technology_bonuses(country.techs).get(
                        "factory_capacity", 0
                    )),
                )
            )
            if factories + queued_factories >= factory_limit:
                return False, (
                    f"В провинции уже достигнут лимит "
                    f"{factory_limit} заводов"
                )
        technology_effects = technology_bonuses(country.techs)
        cost = math.ceil(
            definition["cost"]
            * max(0.5, 1 + technology_effects.get("building_cost", 0))
        )
        if country.money < cost:
            return False, f"Нужно денег: ${cost}"
        construction_speed = max(
            0.5, 1 + technology_effects.get("construction_speed", 0)
        )
        days = max(1, math.ceil(definition["days"] / construction_speed))
        country.money -= cost
        orders.append({
            "province_id": province_id,
            "kind": kind,
            "remaining_days": days,
            "total_days": days,
        })
        location_type = (
            "городе" if province_id in self.city_provinces else "регионе"
        )
        return True, (
            f"Начато строительство: {definition['name']} "
            f"в {location_type} «{province.name}»"
        )

    def _advance_construction(self):
        completed_any = False
        for country_id, orders in list(self.construction_queues.items()):
            if not orders:
                self.construction_queues.pop(country_id, None)
                continue
            queues_by_city = defaultdict(list)
            for order in orders:
                queues_by_city[order.get("province_id")].append(order)
            for province_id, city_orders in queues_by_city.items():
                province = self.provinces_by_id.get(province_id)
                if not province or province.owner != country_id:
                    orders[:] = [
                        order for order in orders
                        if order.get("province_id") != province_id
                    ]
                    continue
                order = city_orders[0]
                order["remaining_days"] -= 1
                if order["remaining_days"] > 0:
                    continue
                kind = order["kind"]
                province.buildings[kind] = (
                    province.buildings.get(kind, 0) + 1
                )
                orders.remove(order)
                completed_any = True
                definition = BUILDING_TYPES[kind]
                location_type = (
                    "городе"
                    if province.id in self.city_provinces else "регионе"
                )
                self.add_event(
                    f"Завершено строительство: {definition['name']} "
                    f"в {location_type} «{province.name}».",
                    notify=country_id == self.player_id,
                )
            if not orders:
                self.construction_queues.pop(country_id, None)
        if completed_any:
            self._refresh_building_effects()

    def _naval_technology_id(self, country_id, technology):
        country = self.countries.get(country_id)
        if self.scenario_id == "ww2":
            tree_country_id = (
                country.rebellion_origin if country and country.rebellion_origin
                else country_id
            )
            return f"ww2_{tree_country_id}_naval_{technology}"
        if self.scenario_id == "zombie":
            return f"survivor_naval_{technology}"
        return f"naval_{technology}"

    def ship_cost(self, country, province, ship_data):
        shipyard_count = (
            province.buildings.get("shipyard", 0)
            * (1 - province.building_damage / 100)
        )
        discount = max(0.8, 1 - shipyard_count * 0.2)
        technology_discount = max(
            0.5,
            1 + technology_bonuses(country.techs).get("ship_cost", 0),
        )
        return math.ceil(ship_data["cost"] * discount * technology_discount)

    def ship_capacity(self, country, ship_data):
        bonus = int(
            technology_bonuses(country.techs).get("ship_capacity", 0)
        )
        return max(1, ship_data["capacity"] + bonus)

    def can_build_ship(self, country_id, province_id, ship_type):
        country = self.countries.get(country_id)
        ship_data = NAVAL_SHIP_TYPES.get(ship_type)
        province = self.provinces_by_id.get(province_id)
        if (
            not country or country.is_defeated or country_id == "zombies"
            or not ship_data or not province
            or province.owner != country_id
            or not self.province_sea_cells.get(province_id)
        ):
            return False
        technology_id = self._naval_technology_id(
            country_id, ship_data["technology"]
        )
        return (
            technology_id in country.techs
            and country.money >= self.ship_cost(country, province, ship_data)
        )

    def build_ship(self, country_id, province_id, ship_type):
        country = self.countries.get(country_id)
        ship_data = NAVAL_SHIP_TYPES.get(ship_type)
        province = self.provinces_by_id.get(province_id)
        if not country or country.is_defeated or country_id == "zombies":
            return False, "Это государство не может строить корабли"
        if not ship_data:
            return False, "Тип корабля не найден"
        if not province or province.owner != country_id:
            return False, "Выберите свою прибрежную провинцию"
        port_cells = self.province_sea_cells.get(province_id)
        if not port_cells:
            return False, f"В провинции «{province.name}» нет порта"
        technology_id = self._naval_technology_id(
            country_id, ship_data["technology"]
        )
        if technology_id not in country.techs:
            return False, "Сначала изучите морскую технологию"
        ship_cost = self.ship_cost(country, province, ship_data)
        if country.money < ship_cost:
            return False, f"Для строительства нужно ${ship_cost}"

        center = self._province_center(province)
        cell_id = min(
            port_cells,
            key=lambda item: math.dist(
                center, self.sea_cells[item]["center"]
            ),
        )
        country.money -= ship_cost
        self.ship_counter += 1
        ship_id = f"{country_id}:ship:{self.ship_counter}"
        self.ships[ship_id] = {
            "id": ship_id,
            "country_id": country_id,
            "type": ship_type,
            "cell_id": cell_id,
            "target_cell_id": None,
            "cargo": {},
        }
        message = (
            f"Построен корабль «{ship_data['name']}» в порту "
            f"«{province.name}»."
        )
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def naval_path(self, source_cell_id, target_cell_id):
        if (
            source_cell_id not in self.sea_cells
            or target_cell_id not in self.sea_cells
        ):
            return []
        if source_cell_id == target_cell_id:
            return [source_cell_id]
        parents = {source_cell_id: None}
        queue = [source_cell_id]
        index = 0
        while index < len(queue):
            current_id = queue[index]
            index += 1
            for neighbor_id in self.sea_cell_neighbors.get(current_id, ()):
                if neighbor_id in parents:
                    continue
                parents[neighbor_id] = current_id
                if neighbor_id == target_cell_id:
                    path = [target_cell_id]
                    while parents[path[-1]] is not None:
                        path.append(parents[path[-1]])
                    return list(reversed(path))
                queue.append(neighbor_id)
        return []

    def order_ship(self, country_id, ship_id, target_cell_id):
        ship = self.ships.get(ship_id)
        if not ship or ship.get("country_id") != country_id:
            return False, "Корабль не найден"
        path = self.naval_path(ship["cell_id"], target_cell_id)
        if not path:
            return False, "До этой морской клетки нет водного маршрута"
        ship["target_cell_id"] = (
            None if len(path) == 1 else target_cell_id
        )
        return True, "Корабль получил приказ на перемещение"

    def embark_divisions(self, country_id, ship_id, division_ids):
        ship = self.ships.get(ship_id)
        if not ship or ship.get("country_id") != country_id:
            return False, "Корабль не найден"
        country = self.countries.get(country_id)
        if not country:
            return False, "Государство корабля не найдено"
        selected_ids = list(dict.fromkeys(division_ids or ()))
        if not selected_ids:
            return False, "Выберите дивизии для погрузки"
        ship_data = NAVAL_SHIP_TYPES[ship["type"]]
        cargo = ship.setdefault("cargo", {})
        capacity = self.ship_capacity(country, ship_data)
        if len(cargo) + len(selected_ids) > capacity:
            return False, "Вместимость корабля будет превышена"
        stacks = [
            self.division_stacks.get(division_id)
            for division_id in selected_ids
        ]
        if any(
            not stack or stack.get("country_id") != country_id
            for stack in stacks
        ):
            return False, "Выбраны неизвестные дивизии"
        for stack in stacks:
            province_id = stack.get("province_id")
            if (
                ship["cell_id"]
                not in self.province_sea_cells.get(province_id, ())
            ):
                return False, (
                    "Дивизии должны находиться в порту рядом с кораблём"
                )
        for division_id, stack in zip(selected_ids, stacks):
            embarked_stack = dict(stack)
            embarked_stack["target_id"] = None
            embarked_stack.pop("embark_ship_id", None)
            cargo[division_id] = embarked_stack
            del self.division_stacks[division_id]
        message = (
            f"На корабль погружено дивизий: {len(selected_ids)}. "
            f"Занято мест: {len(cargo)}/{capacity}."
        )
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def order_divisions_to_ship(self, country_id, ship_id, division_ids):
        ship = self.ships.get(ship_id)
        if not ship or ship.get("country_id") != country_id:
            return False, "Корабль не найден"
        country = self.countries.get(country_id)
        if not country:
            return False, "Государство корабля не найдено"
        selected_ids = list(dict.fromkeys(division_ids or ()))
        if not selected_ids:
            return False, "Выберите дивизии для посадки"
        stacks = [
            self.division_stacks.get(division_id)
            for division_id in selected_ids
        ]
        if any(
            not stack or stack.get("country_id") != country_id
            for stack in stacks
        ):
            return False, "Выбраны неизвестные дивизии"
        ship_data = NAVAL_SHIP_TYPES[ship["type"]]
        already_ordered = {
            division_id
            for division_id, stack in self.division_stacks.items()
            if stack.get("embark_ship_id") == ship_id
        }
        cargo = ship.setdefault("cargo", {})
        capacity = self.ship_capacity(country, ship_data)
        if len(cargo) + len(already_ordered | set(selected_ids)) > capacity:
            return False, "Вместимость корабля будет превышена"

        assignments = []
        for division_id, stack in zip(selected_ids, stacks):
            source_id = stack.get("province_id")
            possible_ports = []
            for port_id, cell_ids in self.province_sea_cells.items():
                port = self.provinces_by_id.get(port_id)
                if (
                    not port or port.owner != country_id
                    or ship["cell_id"] not in cell_ids
                ):
                    continue
                path = self.division_path(country_id, source_id, port_id)
                if path:
                    possible_ports.append((len(path), port_id))
            if not possible_ports:
                return False, "До корабля нет сухопутного маршрута"
            _, port_id = min(possible_ports)
            assignments.append((division_id, stack, port_id))

        loaded = 0
        for division_id, stack, port_id in assignments:
            stack.pop("embark_ship_id", None)
            stack["target_id"] = (
                None if stack["province_id"] == port_id else port_id
            )
            stack["move_cooldown"] = 0
            if stack["province_id"] == port_id:
                cargo[division_id] = dict(stack)
                del self.division_stacks[division_id]
                loaded += 1
            else:
                stack["embark_ship_id"] = ship_id
        message = (
            f"Приказ на посадку отдан для дивизий: {len(selected_ids)}. "
            f"Погружено сразу: {loaded}."
        )
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def _try_embark_ordered_division(self, division_id, stack):
        ship_id = stack.get("embark_ship_id")
        if not ship_id:
            return False
        ship = self.ships.get(ship_id)
        if not ship or ship.get("country_id") != stack.get("country_id"):
            stack.pop("embark_ship_id", None)
            return False
        country = self.countries.get(stack.get("country_id"))
        if not country:
            stack.pop("embark_ship_id", None)
            return False
        province_id = stack.get("province_id")
        if ship["cell_id"] not in self.province_sea_cells.get(province_id, ()):
            return False
        ship_data = NAVAL_SHIP_TYPES[ship["type"]]
        reserved_by_others = sum(
            other_id != division_id
            and other.get("embark_ship_id") == ship_id
            for other_id, other in self.division_stacks.items()
        )
        cargo = ship.setdefault("cargo", {})
        if (
            len(cargo) + reserved_by_others
            >= self.ship_capacity(country, ship_data)
        ):
            stack.pop("embark_ship_id", None)
            return False
        stack.pop("embark_ship_id", None)
        stack["target_id"] = None
        cargo[division_id] = dict(stack)
        del self.division_stacks[division_id]
        return True

    def unload_ship(self, country_id, ship_id, province_id):
        ship = self.ships.get(ship_id)
        province = self.provinces_by_id.get(province_id)
        if not ship or ship.get("country_id") != country_id:
            return False, "Корабль не найден"
        if not province or province.owner != country_id:
            return False, "Высадиться можно только на свою территорию"
        if ship["cell_id"] not in self.province_sea_cells.get(province_id, ()):
            return False, "Корабль должен подойти к берегу"
        cargo = ship.get("cargo", {})
        if not cargo:
            return False, "На корабле нет дивизий"
        for division_id, stack in cargo.items():
            stack["province_id"] = province_id
            stack["target_id"] = None
            stack["move_cooldown"] = 0
            self.division_stacks[division_id] = stack
        count = len(cargo)
        ship["cargo"] = {}
        message = f"Высажено дивизий: {count} в провинции «{province.name}»."
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def land_ship(self, country_id, ship_id, province_id):
        ship = self.ships.get(ship_id)
        province = self.provinces_by_id.get(province_id)
        if not ship or ship.get("country_id") != country_id:
            return False, "Корабль не найден"
        if not province:
            return False, "Прибрежная провинция не найдена"
        if province.owner == country_id:
            return self.unload_ship(country_id, ship_id, province_id)
        if not any(
            province.owner in war.enemies(country_id)
            for war in self.wars_for(country_id)
        ):
            return False, "Высадка на вражеский берег возможна только во время войны"
        if not self.province_sea_cells.get(province_id):
            return False, f"У провинции «{province.name}» нет выхода к морю"
        if ship["cell_id"] not in self.province_sea_cells[province_id]:
            return False, "Сначала подведите корабль к берегу противника"
        cargo = ship.get("cargo", {})
        if not cargo:
            return False, "На корабле нет дивизий для высадки"

        original_cargo = cargo
        ship["cargo"] = {}
        division_ids = list(original_cargo)
        for division_id, stack in original_cargo.items():
            landing_stack = dict(stack)
            landing_stack["province_id"] = province_id
            landing_stack["target_id"] = None
            landing_stack["move_cooldown"] = 0
            self.division_stacks[division_id] = landing_stack

        resolved, message = self.resolve_conflict(
            country_id,
            province.owner,
            target_region_id=province_id,
            division_ids=division_ids,
            amphibious=True,
        )
        captured = resolved and province.owner == country_id
        if captured:
            for division_id in division_ids:
                stack = self.division_stacks.get(division_id)
                if stack:
                    stack["province_id"] = province_id
                    stack["target_id"] = None
        else:
            surviving_cargo = {}
            for division_id, original_stack in original_cargo.items():
                stack = self.division_stacks.pop(division_id, None)
                if stack:
                    stack["province_id"] = original_stack["province_id"]
                    stack["target_id"] = None
                    stack["move_cooldown"] = 0
                    surviving_cargo[division_id] = stack
            ship["cargo"] = surviving_cargo
        return resolved, message

    def _process_ship_orders(self):
        for ship in self.ships.values():
            target_cell_id = ship.get("target_cell_id")
            country = self.countries.get(ship.get("country_id"))
            if not target_cell_id:
                continue
            if not country or country.is_defeated:
                ship["target_cell_id"] = None
                continue
            speed_bonus = technology_bonuses(
                country.techs
            ).get("ship_speed", 0)
            moves_per_day = max(1, 1 + int(speed_bonus))
            for _ in range(moves_per_day):
                path = self.naval_path(ship["cell_id"], target_cell_id)
                if len(path) < 2:
                    ship["target_cell_id"] = None
                    break
                ship["cell_id"] = path[1]
                if ship["cell_id"] == target_cell_id:
                    ship["target_cell_id"] = None
                    break

    def division_path(
        self, country_id, source_id, target_id, avoid_occupied=False,
        exclude_division_id=None, occupied_province_ids=None,
    ):
        source = self.provinces_by_id.get(source_id)
        destination = self.provinces_by_id.get(target_id)
        if not source or not destination:
            return []
        if source_id == target_id:
            return [source_id]
        if avoid_occupied and occupied_province_ids is None:
            occupied_province_ids = {
                stack.get("province_id")
                for division_id, stack in self.division_stacks.items()
                if division_id != exclude_division_id
            }
        war = next(
            (
                item for item in self.wars_for(country_id)
                if (
                    source.owner in item.attackers + item.defenders
                    and destination.owner in item.attackers + item.defenders
                )
            ),
            None,
        )
        if war:
            participants = set(war.attackers + war.defenders)
        elif destination.owner == country_id:
            participants = {country_id}
        else:
            return []
        if source.owner not in participants or destination.owner not in participants:
            return []

        parents = {source_id: None}
        queue = [source_id]
        index = 0
        while index < len(queue):
            current_id = queue[index]
            index += 1
            for neighbor_id in self.province_neighbors.get(current_id, ()):
                if neighbor_id in parents:
                    continue
                neighbor = self.provinces_by_id.get(neighbor_id)
                if not neighbor or neighbor.owner not in participants:
                    continue
                if (
                    avoid_occupied
                    and neighbor_id not in (source_id, target_id)
                    and neighbor_id in occupied_province_ids
                ):
                    continue
                parents[neighbor_id] = current_id
                if neighbor_id == target_id:
                    path = [target_id]
                    while parents[path[-1]] is not None:
                        path.append(parents[path[-1]])
                    return list(reversed(path))
                queue.append(neighbor_id)
        return []

    def order_divisions(self, country_id, target_id, division_ids=None):
        destination = self.provinces_by_id.get(target_id)
        selected = list(division_ids) if division_ids is not None else [
                division_id for division_id, stack in self.division_stacks.items()
                if stack.get("country_id") == country_id
            ]
        if not destination or not selected:
            return False, "Армия или провинция не найдена"
        stacks = [
            self.division_stacks.get(division_id) for division_id in selected
        ]
        if any(
            not stack or stack.get("country_id") != country_id
            for stack in stacks
        ):
            return False, "Выбраны неизвестные дивизии"
        if destination.owner != country_id and not any(
            destination.owner in war.enemies(country_id)
            for war in self.wars_for(country_id)
        ):
            return False, "Вражескую провинцию можно атаковать только во время войны"
        selected_set = set(selected)
        occupying_divisions = [
            division_id
            for division_id, stack in self.division_stacks.items()
            if stack.get("province_id") == destination.id
            and division_id not in selected_set
        ]
        destination_war = next(
            (
                war for war in self.wars_for(country_id)
                if destination.owner in war.attackers + war.defenders
            ),
            None,
        )
        friendly_occupants = [
            division_id
            for division_id in occupying_divisions
            if (
                self.division_stacks[division_id].get("country_id")
                == country_id
                or (
                    destination_war
                    and self.division_stacks[division_id].get("country_id")
                    in destination_war.side(country_id)
                )
            )
        ]
        if friendly_occupants:
            return False, "В этой провинции уже находится дивизия"
        if destination.owner == country_id and len(selected) > 1:
            return False, "Отдавайте приказ о перемещении одной дивизии за раз"

        occupied_province_ids = {
            stack.get("province_id")
            for stack in self.division_stacks.values()
        }
        paths = [
            self.division_path(
                country_id, stack["province_id"], destination.id,
                avoid_occupied=True,
                exclude_division_id=division_id,
                occupied_province_ids=occupied_province_ids,
            )
            for division_id, stack in zip(selected, stacks)
        ]
        if any(not path for path in paths):
            return False, "До этой провинции нет сухопутного маршрута"
        for stack, path in zip(stacks, paths):
            stack["target_id"] = None if len(path) == 1 else destination.id
            stack["move_cooldown"] = 0
            stack["movement_progress"] = 0.0
            if len(path) > 1:
                stack["entrenchment"] = 0.0
        return True, f"Приказ отдан: движение в провинцию «{destination.name}»"

    def _division_movement_days(self, stack, effects=None):
        base_days = (
            4 if stack.get("unit_type", "infantry") == "infantry" else 2
        )
        country = self.countries.get(stack.get("country_id"))
        if effects is None:
            effects = technology_bonuses(country.techs) if country else {}
        winter_resistance = max(
            0, min(1, effects.get("winter_resistance", 0))
        )
        if self.is_winter():
            base_days += 1 - winter_resistance
        return base_days

    def _occupy_division_province(self, country_id, province, war):
        previous_owner = province.owner
        if previous_owner == country_id:
            return
        self._set_region_owner(
            province, country_id, kind="province", occupied=True
        )
        occupied = next(
            (item for item in war.occupied_regions if item["id"] == province.id),
            None,
        )
        if occupied is None:
            war.occupied_regions.append({
                "id": province.id,
                "kind": "province",
                "original_owner": previous_owner,
                "controller": country_id,
            })
        else:
            occupied["controller"] = country_id
        score_gain = (
            32 if self.capital_provinces.get(previous_owner) == province.id
            else 12
        )
        if country_id in war.attackers:
            war.attacker_score += score_gain
        else:
            war.defender_score += score_gain
        war.last_progress_day = self.absolute_day()
        if self.territory_count(previous_owner) == 0:
            side = war.side(country_id)
            self._handle_country_elimination(
                previous_owner, side, source_war=war
            )

    def _process_division_orders(self):
        divisions_by_province = defaultdict(set)
        divisions_by_province_country = defaultdict(int)
        divisions_by_target = defaultdict(list)
        for division_id, stack in self.division_stacks.items():
            province_id = stack.get("province_id")
            country_id = stack.get("country_id")
            if province_id is not None:
                divisions_by_province[province_id].add(division_id)
                divisions_by_province_country[
                    (province_id, country_id)
                ] += 1
            if stack.get("target_id"):
                divisions_by_target[stack["target_id"]].append(division_id)

        def remove_from_index(division_id, province_id, country_id):
            if province_id is None:
                return
            province_divisions = divisions_by_province.get(province_id)
            if province_divisions:
                province_divisions.discard(division_id)
                if not province_divisions:
                    del divisions_by_province[province_id]
            key = (province_id, country_id)
            count = divisions_by_province_country.get(key, 0) - 1
            if count > 0:
                divisions_by_province_country[key] = count
            else:
                divisions_by_province_country.pop(key, None)

        def add_to_index(division_id, province_id, country_id):
            if province_id is None:
                return
            divisions_by_province[province_id].add(division_id)
            key = (province_id, country_id)
            divisions_by_province_country[key] += 1

        def move_division(division_id, stack, province_id):
            old_province_id = stack.get("province_id")
            if old_province_id == province_id:
                return
            country_id = stack.get("country_id")
            remove_from_index(division_id, old_province_id, country_id)
            stack["province_id"] = province_id
            add_to_index(division_id, province_id, country_id)

        attacks = {}
        attacking_divisions = set()
        movement_effects_by_country = {}
        for division_id, stack in list(self.division_stacks.items()):
            if division_id in attacking_divisions:
                continue
            country_id = stack.get("country_id")
            target_id = stack.get("target_id")
            country = self.countries.get(country_id)
            if self._try_embark_ordered_division(division_id, stack):
                continue
            if not target_id:
                stack["entrenchment"] = min(
                    MAX_ENTRENCHMENT,
                    stack.get("entrenchment", 0.0) + ENTRENCHMENT_PER_DAY,
                )
                continue
            if not country or country.is_defeated:
                stack["target_id"] = None
                continue
            movement_effects = movement_effects_by_country.get(country_id)
            if movement_effects is None:
                movement_effects = technology_bonuses(country.techs)
                movement_effects_by_country[country_id] = movement_effects
            move_cooldown = stack.get("move_cooldown", 0)
            if move_cooldown > 0:
                stack["move_cooldown"] = move_cooldown - 1
                continue
            movement_speed = max(
                0.25, 1 + movement_effects.get("movement_speed", 0)
            )
            movement_progress = (
                stack.get("movement_progress", 0.0) + movement_speed
            )
            movement_days = self._division_movement_days(
                stack, movement_effects
            )
            if movement_progress < movement_days:
                stack["movement_progress"] = movement_progress
                continue
            stack["movement_progress"] = movement_progress - movement_days
            path = self.division_path(
                country_id, stack.get("province_id"), target_id,
                avoid_occupied=True, exclude_division_id=division_id,
                occupied_province_ids=divisions_by_province,
            )
            if len(path) < 2:
                stack["target_id"] = None
                continue

            next_province = self.provinces_by_id[path[1]]
            war = next(
                (
                    item for item in self.wars_for(country_id)
                    if next_province.owner in item.attackers + item.defenders
                ),
                None,
            )
            if next_province.owner == country_id or (
                war and next_province.owner in war.side(country_id)
            ):
                if divisions_by_province.get(next_province.id):
                    if next_province.id == target_id:
                        stack["target_id"] = None
                    continue
                move_division(division_id, stack, next_province.id)
                stack["entrenchment"] = 0.0
            elif war and not any(
                divisions_by_province_country.get(
                    (next_province.id, enemy_id), 0
                )
                for enemy_id in war.enemies(country_id)
            ):
                self._occupy_division_province(
                    country_id, next_province, war
                )
                move_division(division_id, stack, next_province.id)
                stack["entrenchment"] = 0.0
            elif not war:
                stack["target_id"] = None
            else:
                attack_key = (country_id, next_province.id)
                attack_ids = attacks.setdefault(attack_key, [])
                if division_id not in attacking_divisions:
                    attack_ids.append(division_id)
                    attacking_divisions.add(division_id)
                for other_id in divisions_by_target.get(
                    next_province.id, ()
                ):
                    if other_id in attacking_divisions:
                        continue
                    other = self.division_stacks.get(other_id)
                    other_province_id = (
                        other.get("province_id") if other else None
                    )
                    if (
                        not other
                        or other.get("country_id") != country_id
                        or other.get("embark_ship_id")
                        or next_province.id not in self.province_neighbors.get(
                            other_province_id, ()
                        )
                    ):
                        continue
                    attack_ids.append(other_id)
                    attacking_divisions.add(other_id)
            if stack.get("province_id") == target_id:
                stack["target_id"] = None

        for (country_id, province_id), division_ids in attacks.items():
            target = self.provinces_by_id.get(province_id)
            if not target:
                continue
            war = self.war_between(country_id, target.owner)
            if not war:
                continue
            defending_ids = [
                division_id
                for division_id in divisions_by_province.get(province_id, ())
                if self.division_stacks[division_id].get("country_id")
                in war.enemies(country_id)
            ]
            combat_ids = set(division_ids)
            combat_ids.update(defending_ids)
            previous_positions = {
                division_id: (
                    self.division_stacks[division_id].get("country_id"),
                    self.division_stacks[division_id].get("province_id"),
                )
                for division_id in combat_ids
                if division_id in self.division_stacks
            }
            success, _ = self.resolve_conflict(
                country_id,
                target.owner,
                target_region_id=province_id,
                cooldown_days=1,
                division_ids=division_ids,
            )
            if not success:
                continue
            for division_id, (previous_country, previous_province) in (
                previous_positions.items()
            ):
                remove_from_index(
                    division_id, previous_province, previous_country
                )
                stack = self.division_stacks.get(division_id)
                if stack:
                    add_to_index(
                        division_id,
                        stack.get("province_id"),
                        stack.get("country_id"),
                    )
            attackers_won = not any(
                self.division_stacks[division_id].get("country_id")
                in war.enemies(country_id)
                for division_id in divisions_by_province.get(province_id, ())
                if division_id in self.division_stacks
            )
            if not attackers_won:
                for division_id in division_ids:
                    stack = self.division_stacks.get(division_id)
                    if stack and stack.get("target_id") == province_id:
                        stack["target_id"] = None
                        stack["move_cooldown"] = 0
                continue
            for division_id in division_ids:
                stack = self.division_stacks.get(division_id)
                if not stack:
                    continue
                stack["move_cooldown"] = 0

    def resolve_conflict(
        self, attacker_id, defender_id, target_region_id=None,
        cooldown_days=7, general_id=None, division_ids=None,
        amphibious=False,
    ):
        attacker = self.countries.get(attacker_id)
        defender = self.countries.get(defender_id)
        war = self.war_between(attacker_id, defender_id)
        if not attacker or not defender or not war:
            return False, "Конфликта нет"
        general = None
        army_share = 1.0
        if general_id is not None:
            general = next(
                (
                    item for item in attacker.generals
                    if item["id"] == general_id
                ),
                None,
            )
            if not general or general.get("target_id") != defender_id:
                return False, "Генерал не назначен против этого государства"
            army_share = self.general_army_share(attacker_id)
        defending_share = 1.0
        defending_division_ids = []
        if division_ids is not None:
            if not division_ids or any(
                self.division_stacks.get(division_id, {}).get("country_id")
                != attacker_id
                for division_id in division_ids
            ):
                return False, "Выбранные дивизии не найдены"
            army_share = min(
                1.0,
                len(division_ids) / max(1, self.division_count(attacker_id)),
            )
        attacking_side = war.side(attacker_id)
        defending_side = war.enemies(attacker_id)
        if defender_id not in defending_side:
            return False, "Государства находятся на одной стороне конфликта"
        if division_ids is None and attacker.money < 120:
            return False, "Нужно 120 денег на подготовку операции"
        ready_day = attacker.battle_cooldowns.get(defender_id, 0)
        if division_ids is None and self.absolute_day() < ready_day:
            return False, f"Следующая операция будет доступна через {ready_day - self.absolute_day()} дней"
        fronts, kind = self._front_regions([attacker_id], defending_side)
        fronts = [region for region in fronts if region.owner == defender_id]
        if amphibious:
            target = self.provinces_by_id.get(target_region_id)
            if (
                not target or target.owner != defender_id
                or not self.province_sea_cells.get(target.id)
            ):
                return False, "Цель высадки должна быть вражеской прибрежной провинцией"
            kind = "province"
            fronts = [target]
        elif target_region_id:
            region_index = self.provinces_by_id if kind == "province" else self.regions_by_id
            target = region_index.get(target_region_id)
            if target not in fronts:
                return False, "Эта территория не соединена с фронтом"
            fronts = [target]
        if not fronts:
            return False, "Нет сухопутного доступа к территориям противника"

        target = self._prioritize_front_target(
            fronts, kind, war, [defender_id], target_country_id=defender_id
        )
        defending_country = self.countries[target.owner]
        zombie_water_breach = (
            war.objective.get("type") == "zombie_outbreak"
            and attacker_id == "zombies"
            and not any(
                self.provinces_by_id[neighbor_id].owner == "zombies"
                for neighbor_id in self.province_neighbors.get(target.id, ())
            )
        )
        if (
            zombie_water_breach
            and self.absolute_day() < self.zombie_breach_ready_day
        ):
            return False, (
                "Следующий морской прорыв заражённых будет доступен через "
                f"{self.zombie_breach_ready_day - self.absolute_day()} дней"
            )
        if division_ids is None:
            attacker.money -= 120
        if division_ids is not None:
            division_attacks = [
                self.division_stats(division_id)["attack"]
                for division_id in division_ids
            ]
            attack_score = sum(division_attacks)
            defending_division_ids = [
                division_id
                for division_id, stack in self.division_stacks.items()
                if stack.get("country_id") in defending_side
                and stack.get("province_id") == target.id
            ]
            defending_share = max(
                0.15,
                min(
                    1.0,
                    len(defending_division_ids)
                    / max(1, self.division_count(defender_id)),
                ),
            )
            defend_score = sum(
                self.division_stats(division_id)["defense"]
                for division_id in defending_division_ids
            )
            terrain = getattr(target, "terrain", "plains")
            if not defending_division_ids:
                defend_score = (
                    4.5 * TERRAIN_DEFENSE_MULTIPLIER.get(terrain, 1.0)
                )
                if self.capital_provinces.get(defender_id) == target.id:
                    defend_score += 3.5
            else:
                defend_score *= TERRAIN_DEFENSE_MULTIPLIER.get(terrain, 1.0)
                if self.capital_provinces.get(defender_id) == target.id:
                    defend_score += 3.5
            if (
                war.objective.get("type") == "zombie_outbreak"
                and attacker_id == "zombies"
            ):
                attack_score *= 0.9 if zombie_water_breach else 1.25
        elif war.objective.get("type") == "zombie_outbreak":
            attack_score = attacker.military_strength(self)
            defend_score = defending_country.military_strength(self)
            if attacker_id == "zombies":
                attack_score *= 0.9 if zombie_water_breach else 1.25
        else:
            attack_score = sum(
                self.countries[item].military_strength(self)
                for item in attacking_side
            )
            defend_score = sum(
                self.countries[item].military_strength(self)
                for item in defending_side
            )
        terrain = getattr(target, "terrain", "plains")
        attack_score *= TERRAIN_ATTACK_MULTIPLIER.get(terrain, 1.0)
        if division_ids is None:
            defend_score *= TERRAIN_DEFENSE_MULTIPLIER.get(terrain, 1.0)
            if self.capital_provinces.get(defender_id) == target.id:
                defend_score += 3.5
        if general:
            attacker_strength = attacker.military_strength(self)
            attack_score += attacker_strength * (
                army_share * (1 + GENERAL_ATTACK_BONUS) - 1
            )
        winter_battle = self.is_winter()
        winter_attack_loss = 1 - WINTER_ATTACK_MULTIPLIER
        if winter_battle:
            winter_resistance = max(
                0,
                min(
                    1,
                    technology_bonuses(attacker.techs).get(
                        "winter_resistance", 0
                    ),
                ),
            )
            winter_attack_loss *= 1 - winter_resistance
            attack_score *= 1 - winter_attack_loss
        if division_ids is None:
            attack_score *= self.rng.uniform(0.85, 1.15)
            defend_score *= self.rng.uniform(0.85, 1.15)
            attacker.battle_cooldowns[defender_id] = (
                self.absolute_day() + max(
                    14 if zombie_water_breach else 1,
                    cooldown_days,
                )
            )
        if zombie_water_breach:
            self.zombie_breach_ready_day = (
                self.absolute_day() + self.zombie_breach_interval()
            )
        war.battles += 1
        attackers_won = attack_score >= defend_score
        if division_ids is not None:
            self._apply_division_battle_losses(
                division_ids,
                defending_division_ids,
                target.id,
                attackers_won,
                attack_score,
                defend_score,
            )
        if attack_score >= defend_score and division_ids is not None and not amphibious:
            if attacker_id in war.attackers:
                war.attacker_score += 8
            else:
                war.defender_score += 8
            result = (
                f"{attacker.name} выбивает защитников из региона "
                f"«{target.name}». Провинция осталась за {defender.name}; "
                "для захвата отдайте приказ о продвижении."
            )
        elif attack_score >= defend_score:
            previous_owner = target.owner
            self._set_region_owner(
                target, attacker_id,
                kind="province" if kind == "province" else "region",
                occupied=True,
            )
            occupied = next(
                (item for item in war.occupied_regions if item["id"] == target.id),
                None,
            )
            if occupied is None:
                war.occupied_regions.append({
                    "id": target.id,
                    "kind": kind,
                    "original_owner": previous_owner,
                    "controller": attacker_id,
                })
            else:
                occupied["controller"] = attacker_id
            captured_capital = (
                self.capital_provinces.get(defending_country.id) == target.id
            )
            score_gain = 32 if captured_capital else 12
            result = (
                f"Победа в операции: {attacker.name} занимает регион "
                f"«{target.name}» у {defending_country.name}."
            )
            if captured_capital:
                defending_country.stability = max(0, defending_country.stability - 15)
                defending_country.government_support = max(
                    0, defending_country.government_support - 18
                )
                defending_country.war_exhaustion = min(
                    100, defending_country.war_exhaustion + 20
                )
                result += f" Захвачена столица государства {defending_country.name}!"
            if attacker_id in war.attackers:
                war.attacker_score += score_gain
            else:
                war.defender_score += score_gain
            war.last_progress_day = self.absolute_day()
        else:
            if attacker_id in war.attackers:
                war.defender_score += 10
            else:
                war.attacker_score += 10
            result = f"Операция не удалась: {defending_country.name} удерживает регион «{target.name}»."
        if division_ids is not None:
            result += (
                f" Атака {attack_score:.1f} против обороны "
                f"{defend_score:.1f}."
            )
        if winter_battle:
            result += (
                " Зимняя погода: сила атаки снижена на "
                f"{winter_attack_loss * 100:.0f}%."
            )
        self._apply_conflict_losses(
            war, attacker, defending_country, attackers_won,
            attacker_share=army_share,
            defender_share=defending_share,
        )
        for participant_id in war.attackers + war.defenders:
            participant = self.countries[participant_id]
            for enemy_id in war.enemies(participant_id):
                participant.relations[enemy_id] = max(
                    -100, participant.relations.get(enemy_id, 0) - 2
                )
        if attacker.war_exhaustion >= 90:
            result += " Усталость армии критическая."
        self.add_event(
            result,
            notify=self.player_id in (attacker_id, defending_country.id),
            modal=False,
        )
        if self.territory_count(defending_country.id) == 0:
            self._handle_country_elimination(
                defending_country.id, attacking_side, source_war=war
            )
        self._update_zombie_scenario_outcome()
        return True, result

    def _prioritize_front_target(
        self, fronts, kind, war, defender_ids, target_country_id=None
    ):
        if not fronts:
            return None
        region_index = self.provinces_by_id if kind == "province" else self.regions_by_id
        adjacency = self.province_neighbors if kind == "province" else self.region_neighbors
        target_country_id = target_country_id or war.objective.get("target")
        capital_id = self.capital_provinces.get(target_country_id)
        if not capital_id or capital_id not in region_index:
            capital_id = next(
                (
                    self.capital_provinces.get(country_id)
                    for country_id in defender_ids
                    if self.capital_provinces.get(country_id) in region_index
                ),
                None,
            )
        capital = region_index.get(capital_id)
        if not capital or capital.owner not in defender_ids:
            return self.rng.choice(fronts)

        distances = {capital.id: 0}
        queue = [capital.id]
        for region_id in queue:
            for neighbor_id in adjacency.get(region_id, ()):
                neighbor = region_index[neighbor_id]
                if neighbor.owner in defender_ids and neighbor_id not in distances:
                    distances[neighbor_id] = distances[region_id] + 1
                    queue.append(neighbor_id)

        reachable_fronts = [
            region for region in fronts if region.id in distances
        ]
        if not reachable_fronts:
            return self.rng.choice(fronts)
        best_distance = min(distances[region.id] for region in reachable_fronts)
        best_fronts = [
            region for region in reachable_fronts
            if distances[region.id] == best_distance
        ]
        return self.rng.choice(best_fronts)

    def _transfer_remaining_territory(self, defender_id, attacker_id):
        for province in self.provinces:
            if province.owner == defender_id:
                self._set_region_owner(
                    province, attacker_id, "province", occupied=False,
                    update_neighbors=False,
                )
        for region in self.regions:
            if region.owner == defender_id:
                self._set_region_owner(
                    region, attacker_id, "region", occupied=False,
                    update_neighbors=False,
                )
        for region in self.detailed_regions:
            if region.owner == defender_id:
                self._set_region_owner(
                    region, attacker_id, occupied=False, update_neighbors=False
                )

    def _apply_conflict_losses(
        self, war, attacker, defender, attackers_won,
        attacker_share=1.0, defender_share=1.0,
    ):
        attacker_fraction = self.rng.uniform(0.004, 0.014) if attackers_won else self.rng.uniform(0.012, 0.032)
        defender_fraction = self.rng.uniform(0.012, 0.032) if attackers_won else self.rng.uniform(0.004, 0.014)
        for country, fraction in (
            (attacker, attacker_fraction * attacker_share),
            (defender, defender_fraction * defender_share),
        ):
            losses = min(country.army_size, max(1, int(country.army_size * fraction)))
            country.army_size -= losses
            war.casualties[country.id] = war.casualties.get(country.id, 0) + losses
        attacker.war_support = max(0, attacker.war_support - (4 if attackers_won else 10))
        defender.war_support = max(0, defender.war_support - (10 if attackers_won else 4))
        attacker_fatigue = 1 + ideology_bonuses(
            attacker.ideology, attacker.ideology_upgrades
        ).get("war_exhaustion", 0)
        defender_fatigue = 1 + ideology_bonuses(
            defender.ideology, defender.ideology_upgrades
        ).get("war_exhaustion", 0)
        attacker.war_exhaustion = min(
            100, attacker.war_exhaustion
            + (4 if attackers_won else 8) * attacker_fatigue
        )
        defender.war_exhaustion = min(
            100, defender.war_exhaustion
            + (8 if attackers_won else 4) * defender_fatigue
        )
        attacker.army_readiness = max(10, attacker.army_readiness - (3 if attackers_won else 8))
        defender.army_readiness = max(10, defender.army_readiness - (8 if attackers_won else 3))
        attacker.military = max(0, attacker.military - (1 if attackers_won else 3))
        defender.military = max(0, defender.military - (3 if attackers_won else 1))
        losing_country = defender if attackers_won else attacker
        losing_country.stability = max(0, losing_country.stability - (4 if attackers_won else 3))

    def _apply_division_battle_losses(
        self, attacking_ids, defending_ids, province_id, attackers_won,
        attack_score=None, defense_score=None,
    ):
        attack_score = max(
            0.1,
            attack_score if attack_score is not None else sum(
                self.division_stats(division_id)["attack"]
                for division_id in attacking_ids
                if division_id in self.division_stacks
            ),
        )
        defense_score = max(
            0.1,
            defense_score if defense_score is not None else sum(
                self.division_stats(division_id)["defense"]
                for division_id in defending_ids
                if division_id in self.division_stacks
            ),
        )
        attacker_damage = max(
            5.0, min(35.0, 18.0 * defense_score / attack_score)
        )
        defender_damage = max(
            5.0, min(35.0, 18.0 * attack_score / defense_score)
        )
        for division_id in attacking_ids:
            stack = self.division_stacks.get(division_id)
            if not stack:
                continue
            self._damage_division(stack, attacker_damage)
            if stack.get("health", stack.get("strength", 0)) <= 0:
                del self.division_stacks[division_id]

        for division_id in defending_ids:
            stack = self.division_stacks.get(division_id)
            if not stack:
                continue
            max_health = self._division_max_health(stack)
            health_before = max(
                0.0,
                float(stack.get("health", stack.get("strength", max_health))),
            )
            self._damage_division(stack, defender_damage)
            if attackers_won:
                if health_before / max_health < 0.20:
                    del self.division_stacks[division_id]
                    continue
                retreat_province = self._find_division_retreat(
                    division_id, province_id
                )
                if not retreat_province:
                    del self.division_stacks[division_id]
                    continue
                stack["province_id"] = retreat_province.id
                stack["target_id"] = None
                stack["retreats"] = stack.get("retreats", 0) + 1
                stack["entrenchment"] = 0.0
                stack["move_cooldown"] = 0
                self._set_division_health(stack, max_health * 0.05)
            elif stack.get("health", stack.get("strength", 0)) <= 0:
                del self.division_stacks[division_id]

    def _damage_division(self, stack, damage):
        max_health = self._division_max_health(stack)
        health = max(
            0.0,
            float(stack.get("health", stack.get("strength", max_health))),
        )
        damage_amount = max_health * damage / 100
        self._set_division_health(stack, max(0.0, health - damage_amount))
        components = stack.setdefault("components", {})
        for component, amount in components.items():
            components[component] = max(
                0.0, amount * (1 - damage / 100)
            )

    def _find_division_retreat(self, division_id, source_province_id):
        stack = self.division_stacks.get(division_id)
        if not stack:
            return None
        country_id = stack.get("country_id")
        occupied_provinces = {
            other.get("province_id")
            for other_id, other in self.division_stacks.items()
            if other_id != division_id
        }
        frontier = list(self.province_neighbors.get(source_province_id, ()))
        visited = {source_province_id}
        while frontier:
            next_frontier = []
            candidates = []
            for province_id in frontier:
                if province_id in visited:
                    continue
                visited.add(province_id)
                province = self.provinces_by_id.get(province_id)
                if not province or province.owner != country_id:
                    continue
                next_frontier.extend(
                    self.province_neighbors.get(province_id, ())
                )
                if province_id not in occupied_provinces:
                    candidates.append(province)
            if candidates:
                return min(candidates, key=lambda province: province.id)
            frontier = next_frontier
        return None

    def can_capitulate(self, war, requester_id=None):
        if isinstance(war, str):
            war = self.wars.get(war)
        if not war or war.status != "active":
            return False
        if war.objective.get("type") == "zombie_outbreak":
            return False
        winners, losers = self._winning_sides(war)
        if requester_id is not None and requester_id not in winners:
            return False
        target_id = war.objective.get("target")
        if target_id not in losers:
            target_id = max(
                losers,
                key=lambda item: (
                    self.countries[item].war_exhaustion,
                    100 - self.countries[item].war_support,
                ),
                default=None,
            )
        target = self.countries.get(target_id)
        if not target or not winners:
            return False
        winning_score = war.attacker_score if winners == war.attackers else war.defender_score
        losing_score = war.defender_score if winners == war.attackers else war.attacker_score
        score_margin = winning_score - losing_score
        started = war.started_territories.get(target_id, 0)
        remaining = self.territory_count(target_id)
        capital_id = self.capital_provinces.get(target_id)
        capital = self.provinces_by_id.get(capital_id)
        capital_lost = capital is not None and capital.owner != target_id
        lost_share = 1 - remaining / max(1, started)
        decisive_defeat = not target.is_player and (
            capital_lost and lost_share >= 0.65
            or lost_share >= 0.55 and target.war_exhaustion >= 85
            and target.war_support <= 15
        )
        exhausted_defeat = (
            lost_share >= 0.35
            and target.war_exhaustion >= 85
            and target.war_support <= 15
            and score_margin >= 35
        )
        return (
            remaining == 0
            or decisive_defeat
            or exhausted_defeat
            or (
                score_margin >= 60
                and lost_share >= 0.45
                and target.war_exhaustion >= 70
                and target.war_support <= 20
            )
        )

    def settle_war(self, first_id, second_id, terms="status_quo"):
        war = self.war_between(first_id, second_id)
        if not war:
            return False, "Активная война не найдена"
        if war.objective.get("type") == "zombie_outbreak":
            return False, "Заражённым нельзя предложить мир в этом сценарии"
        if terms not in {"status_quo", "transfer", "reparations", "capitulation"}:
            return False, "Неизвестный вариант мирного договора"
        if terms == "capitulation" and not self.can_capitulate(war, first_id):
            return False, "Требовать капитуляцию может только побеждающая сторона после тяжёлых потерь противника"

        winners, losers = self._winning_sides(war)
        victor_id = max(winners, key=lambda item: self.countries[item].military_strength(self))
        loser_id = war.objective.get("target")
        if loser_id not in losers:
            loser_id = max(
                losers,
                key=lambda item: (
                    self.countries[item].war_exhaustion,
                    100 - self.countries[item].war_support,
                ),
            )

        if terms == "status_quo":
            self._restore_war_territories(war)
        elif terms == "transfer":
            self._finalize_war_territories(war, winners)
        elif terms == "reparations":
            loser = self.countries[loser_id]
            victor = self.countries[victor_id]
            available_funds = max(0, loser.money)
            payment = min(available_funds, 2000, max(100, available_funds * 0.18))
            loser.money -= payment
            victor.money += payment
            self._finalize_war_territories(war, winners)
        else:
            territory_victor_id = self._capitulation_territory_recipient(
                war, loser_id, winners, victor_id
            )
            self._transfer_remaining_territory(
                loser_id, territory_victor_id
            )
            self._finalize_war_territories(war, winners)

        self._refresh_country_neighbors()
        participants = list(war.attackers + war.defenders)
        self._end_war(war, terms)
        for participant_id in participants:
            if self.territory_count(participant_id) == 0:
                self._handle_country_elimination(participant_id, winners)
        descriptions = {
            "status_quo": "перемирие восстановило довоенные границы",
            "transfer": "стороны закрепили занятые территории",
            "reparations": "мирный договор предусматривает компенсацию",
            "capitulation": f"{self.countries[loser_id].name} капитулирует",
        }
        message = f"Война завершена: {descriptions[terms]}."
        player_in_war = self.player_id in war.attackers + war.defenders
        self.add_event(message, notify=player_in_war, modal=player_in_war)
        return True, message

    def _capitulation_territory_recipient(
        self, war, loser_id, winners, default_victor_id
    ):
        winner_ids = set(winners)
        occupied_counts = {}
        for item in war.occupied_regions:
            controller_id = item.get("controller")
            if (
                item.get("original_owner") != loser_id
                or controller_id not in winner_ids
            ):
                continue
            region_index = (
                self.provinces_by_id
                if item.get("kind") == "province"
                else self.regions_by_id
            )
            region = region_index.get(item.get("id"))
            if region and region.owner == controller_id:
                occupied_counts[controller_id] = (
                    occupied_counts.get(controller_id, 0) + 1
                )
        if occupied_counts:
            return max(
                occupied_counts,
                key=lambda country_id: (
                    occupied_counts[country_id],
                    self.countries[country_id].military_strength(self),
                ),
            )

        adjacent_winners = winner_ids & self.country_neighbors.get(
            loser_id, set()
        )
        if adjacent_winners:
            return max(
                adjacent_winners,
                key=lambda country_id: self.countries[
                    country_id
                ].military_strength(self),
            )
        return default_victor_id

    def _winning_sides(self, war):
        if war.attacker_score == war.defender_score:
            attacker_strength = sum(
                self.countries[country_id].military_strength(self) for country_id in war.attackers
            )
            defender_strength = sum(
                self.countries[country_id].military_strength(self) for country_id in war.defenders
            )
            attackers_won = attacker_strength >= defender_strength
        else:
            attackers_won = war.attacker_score > war.defender_score
        return (
            (war.attackers, war.defenders)
            if attackers_won else (war.defenders, war.attackers)
        )

    def _restore_war_territories(self, war):
        for item in reversed(war.occupied_regions):
            region = (
                self.provinces_by_id.get(item["id"])
                if item["kind"] == "province"
                else self.regions_by_id.get(item["id"])
            )
            if region:
                kind = "province" if item["kind"] == "province" else "region"
                self._set_region_owner(
                    region, item["original_owner"], kind, occupied=False,
                    update_neighbors=False,
                )

    def _finalize_war_territories(self, war, winning_side):
        winners = set(winning_side)
        for item in war.occupied_regions:
            region = (
                self.provinces_by_id.get(item["id"])
                if item["kind"] == "province"
                else self.regions_by_id.get(item["id"])
            )
            if not region:
                continue
            if region.owner not in winners and item["original_owner"] in winners:
                kind = "province" if item["kind"] == "province" else "region"
                self._set_region_owner(
                    region, item["original_owner"], kind, occupied=False,
                    update_neighbors=False,
                )
            else:
                self._set_region_owner(
                    region, region.owner, occupied=False, update_neighbors=False
                )

    def _end_war(self, war, settlement):
        absolute_day = self.absolute_day()
        for attacker_id in war.attackers:
            attacker = self.countries[attacker_id]
            attacker.recovery_ready_day = max(
                attacker.recovery_ready_day, absolute_day + 30
            )
            attacker.wars.difference_update(war.defenders)
            for defender_id in war.defenders:
                attacker.battle_cooldowns.pop(defender_id, None)
                attacker.truce_until[defender_id] = absolute_day + 120
                attacker.relations[defender_id] = min(
                    100, attacker.relations.get(defender_id, -100) + 15
                )
        for defender_id in war.defenders:
            defender = self.countries[defender_id]
            defender.recovery_ready_day = max(
                defender.recovery_ready_day, absolute_day + 30
            )
            defender.wars.difference_update(war.attackers)
            for attacker_id in war.attackers:
                defender.battle_cooldowns.pop(attacker_id, None)
                defender.truce_until[attacker_id] = absolute_day + 120
                defender.relations[attacker_id] = min(
                    100, defender.relations.get(attacker_id, -100) + 15
                )
        war.status = "ended"
        war.settlement = settlement
        war.ended_day = absolute_day
        war.peace_offer = None
        self.map_revision += 1

    def _handle_country_elimination(self, country_id, winning_side=None, source_war=None):
        country = self.countries.get(country_id)
        if not country or self.territory_count(country_id) > 0:
            return False
        active_wars = list(self.wars_for(country_id))
        if country.is_defeated and not active_wars:
            return False

        country.is_defeated = True
        elimination_winners = list(dict.fromkeys(winning_side or ()))
        if not elimination_winners:
            elimination_winners = list(dict.fromkeys(
                participant_id
                for war in active_wars
                for participant_id in war.enemies(country_id)
            ))
        if elimination_winners:
            default_recipient = max(
                elimination_winners,
                key=lambda item: self.countries[
                    item
                ].military_strength(self),
            )
            recipient_id = (
                self._capitulation_territory_recipient(
                    source_war,
                    country_id,
                    elimination_winners,
                    default_recipient,
                )
                if source_war else default_recipient
            )
            self._transfer_remaining_territory(country_id, recipient_id)

        for war in active_wars:
            enemies = list(war.enemies(country_id))
            winners = (
                list(winning_side)
                if war is source_war and winning_side
                else enemies
            )
            country.wars.difference_update(enemies)
            for participant_id in war.attackers + war.defenders:
                if participant_id != country_id:
                    self.countries[participant_id].wars.discard(country_id)

            remaining_occupied = []
            for item in war.occupied_regions:
                if item["original_owner"] != country_id:
                    remaining_occupied.append(item)
                    continue
                region_index = (
                    self.provinces_by_id
                    if item["kind"] == "province" else self.regions_by_id
                )
                region = region_index.get(item["id"])
                if region:
                    self._set_region_owner(
                        region, region.owner, item["kind"],
                        occupied=False, update_neighbors=False,
                    )
            war.occupied_regions = remaining_occupied
            war.attackers = [
                item for item in war.attackers if item != country_id
            ]
            war.defenders = [
                item for item in war.defenders if item != country_id
            ]
            self.map_revision += 1
            if war.peace_offer and country_id in (
                war.peace_offer["proposer"], war.peace_offer["recipient"]
            ):
                war.peace_offer = None

            if not war.attackers or not war.defenders:
                self._finalize_war_territories(war, winners)
                self._end_war(
                    war,
                    "capitulation" if war is source_war else "elimination",
                )
                self.add_event(
                    f"Война завершена после разгрома государства {country.name}.",
                    notify=self.player_id in winners,
                    modal=self.player_id in winners,
                )
            elif war.objective.get("target") == country_id:
                reference_id = war.attackers[0]
                replacement = next(iter(war.enemies(reference_id)), None)
                war.objective = dict(war.objective, target=replacement)

        if country.alliance:
            ally = self.countries.get(country.alliance)
            if ally and ally.alliance == country_id:
                ally.alliance = None
                if ally.treaties.get(country_id, {}).get("type") == "alliance":
                    del ally.treaties[country_id]
                self.add_event(
                    f"Союз с государством {country.name} распущен после его поражения.",
                    notify=country_id == self.player_id or ally.id == self.player_id,
                    modal=country_id == self.player_id or ally.id == self.player_id,
                )
            country.alliance = None
        for partner_id in set(country.treaties) | set(country.pacts):
            partner = self.countries.get(partner_id)
            if not partner:
                continue
            partner.treaties.pop(country_id, None)
            partner.pacts.pop(country_id, None)
        country.treaties.clear()
        country.pacts.clear()
        country.wars.clear()
        self._refresh_country_neighbors()
        if country_id == self.player_id:
            self.time.paused = True
        self.add_event(
            f"{country.name} потеряло последнюю территорию и считается поверженным.",
            notify=(
                country_id == self.player_id
                or self.player_id in (winning_side or ())
            ),
            modal=country_id == self.player_id,
        )
        self._update_zombie_scenario_outcome()
        return True

    def change_ideology(self, country_id, ideology_id):
        country = self.countries.get(country_id)
        if not country or ideology_id not in self.ideology_options_for(country_id):
            return False, "Эта идеология недоступна в выбранном сценарии"
        result = adopt(country, ideology_id)
        if result[0]:
            self.add_event(result[1], notify=country_id == self.player_id)
        return result

    def start_political_course(self, country_id, course_id):
        country = self.countries.get(country_id)
        if not country or country.is_defeated:
            return False, "Государство недоступно"
        self.political_courses_for(country_id)
        course = COURSES_BY_ID.get(course_id)
        if not course:
            return False, "Политический курс не найден"
        if not course_available(self, country, course_id):
            return False, "Этот политический курс сейчас недоступен"
        country.active_political_course = {
            "id": course_id,
            "remaining_days": course["days"],
            "total_days": course["days"],
        }
        message = (
            f"Начат политический курс «{course['name']}»: "
            f"{course['days']} дней"
        )
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def _advance_political_course(self, country):
        active = country.active_political_course
        if not active:
            return
        active["remaining_days"] -= 1
        if active["remaining_days"] > 0:
            return
        course = COURSES_BY_ID[active["id"]]
        country.active_political_course = None
        if course.get("start_rebellion"):
            if country.id != self.player_id:
                self.add_event(
                    "Восстание не началось: политический курс доступен только игроку.",
                    notify=False,
                )
                return
            success, message = self._create_rebellion(
                country,
                player_controlled=True,
                rebel_ideology=course.get("rebel_ideology", "democracy"),
            )
            if not success:
                self.add_event(
                    f"Восстание не началось: {message}.",
                    notify=country.id == self.player_id,
                )
                return
            rebel = self.countries[self.player_id]
            rebel.political_policies.add(course["id"])
            self._apply_course_immediate(rebel, course["immediate"])
            return

        country.political_policies.add(course["id"])
        if course.get("change_leader"):
            country.leadership_term += 1
            title = {
                "communism": "Председатель правительства",
                "fascism": "Национальный лидер",
                "monarchy": "Монарх",
                "democracy": "Президент",
                "z_emergency": "Чрезвычайный совет",
                "z_science": "Научный совет",
                "z_defense": "Командование обороны",
                "z_horde": "Коллективный разум",
            }.get(country.ideology, "Глава государства")
            country.leader = f"{title} №{country.leadership_term}"
        self._apply_course_immediate(country, course["immediate"])

        partner_id = course.get("partner")
        consequences = [
            f"{key}: {value:+g}" for key, value in course["immediate"].items()
        ]
        if partner_id:
            partner = self.countries[partner_id]
            pact_type = course.get("pact_type", "non_aggression")
            expires = None
            if pact_type == "non_aggression":
                expires = self.absolute_day() + course["pact_days"]
                country.pacts[partner_id] = expires
                partner.pacts[country.id] = expires
            elif pact_type == "trade":
                expires = self.absolute_day() + course["treaty_days"]
            elif pact_type == "alliance":
                country.alliance = partner.id
                partner.alliance = country.id
                country.relations[partner.id] = max(
                    60, country.relations.get(partner.id, 0)
                )
                partner.relations[country.id] = max(
                    60, partner.relations.get(country.id, 0)
                )

            country.treaties[partner_id] = {
                "id": course["id"],
                "name": course["name"],
                "type": pact_type,
                "expires": expires,
                "bonuses": course["bonuses"],
            }
            partner.treaties[country.id] = {
                "id": course["id"],
                "name": course["name"],
                "type": pact_type,
                "expires": expires,
                "bonuses": course.get("partner_bonuses", {}),
            }
            self._apply_course_immediate(
                partner, course.get("partner_immediate", {})
            )
            relation_change = course["relation_change"]
            country.relations[partner_id] = min(
                100, country.relations.get(partner_id, 0) + relation_change
            )
            partner.relations[country.id] = min(
                100, partner.relations.get(country.id, 0) + relation_change
            )
            consequences.append(
                f"{course['name']} с государством {partner.name}"
            )
            if expires is not None:
                consequences.append(
                    f"Договор действует до дня {expires}"
                )
            for key, value in course.get("partner_immediate", {}).items():
                consequences.append(
                    f"{partner.name}: {key} {value:+g}"
                )

        effects = "; ".join(consequences) or "договор вступил в силу"
        self.add_event(
            f"Завершён политический курс «{course['name']}».",
            notify=country.id == self.player_id,
            consequences=effects,
        )

    @staticmethod
    def _apply_course_immediate(country, effects):
        bounds = {
            "stability": (0, 100),
            "government_support": (0, 100),
            "army_readiness": (0, 100),
            "unrest": (0, 100),
            "industry": (0, 100),
            "development": (0, 100),
            "economy_level": (1, 10),
            "military": (0, 100),
            "war_support": (0, 100),
            "war_exhaustion": (0, 100),
            "food": (0, 100),
            "energy": (0, 100),
        }
        for field, amount in effects.items():
            if field == "money":
                country.money = max(0, country.money + amount)
            elif field in bounds:
                minimum, maximum = bounds[field]
                setattr(
                    country, field,
                    max(minimum, min(maximum, getattr(country, field) + amount)),
                )
            elif field in ("army_size", "research_points", "political_power"):
                setattr(country, field, max(0, getattr(country, field) + amount))

    def develop_ideology(self, country_id, doctrine_id):
        country = self.countries[country_id]
        if self.scenario_id != "zombie":
            result = develop_ideology(country, doctrine_id)
            if result[0]:
                self.add_event(result[1], notify=country_id == self.player_id)
            return result
        if country.active_upgrade:
            return False, "Сначала дождитесь завершения текущей прокачки"
        valid, result = validate_development(country, doctrine_id)
        if not valid:
            return False, result
        node = result
        country.political_power -= node["cost"]
        days = max(5, min(30, math.ceil(node["cost"] / 8)))
        return self._start_upgrade(country, "ideology", doctrine_id, days)

    def research_technology(self, country_id, technology_id):
        country = self.countries[country_id]
        tree = self.technology_tree_for(country_id)
        if self.scenario_id != "zombie":
            result = research(country, technology_id, tree)
            if result[0]:
                self._refresh_building_effects()
                self.add_event(result[1], notify=country_id == self.player_id)
            return result
        if country.active_upgrade:
            return False, "Сначала дождитесь завершения текущей прокачки"
        valid, result = validate_research(country, technology_id, tree)
        if not valid:
            return False, result
        node = result
        country.money -= node["cost"]
        country.research_points -= node["points"]
        country.political_power -= node.get("political_power_cost", 0)
        days = max(5, min(35, math.ceil(node["points"] / 2)))
        return self._start_upgrade(country, "technology", technology_id, days)

    def start_emergency_measure(self, country_id, measure_id):
        if self.scenario_id != "zombie":
            return False, "Экстренные меры доступны только в сценарии 2031 года"
        country = self.countries.get(country_id)
        if not country or country.is_defeated or country_id == "zombies":
            return False, "Это государство не может вводить меры защиты"
        available, result = emergency_measure_available(
            country, measure_id, self
        )
        if not available:
            return False, result
        measure = result
        country.money -= measure["cost"]
        country.research_points -= measure["points"]
        return self._start_upgrade(
            country, "emergency_measure", measure_id, measure["days"]
        )

    def _start_upgrade(self, country, kind, upgrade_id, days):
        if country.active_upgrade:
            return False, "Сначала дождитесь завершения текущей прокачки"
        country.active_upgrade = {
            "kind": kind,
            "id": upgrade_id,
            "remaining_days": days,
        }
        name = self._upgrade_name(kind, upgrade_id)
        message = f"Начата прокачка «{name}»: завершение через {days} дней."
        self.add_event(message, notify=country.id == self.player_id)
        return True, message

    def _upgrade_name(self, kind, upgrade_id):
        if kind == "technology":
            for country_id in self.countries:
                node = next(
                    (
                        node for node in self.technology_tree_for(country_id)
                        if node["id"] == upgrade_id
                    ),
                    None,
                )
                if node:
                    return node["name"]
        if kind == "ideology":
            for country_id in self.countries:
                node = next(
                    (
                        node for node in self.ideology_tree_for(country_id)
                        if node["id"] == upgrade_id
                    ),
                    None,
                )
                if node:
                    return node["name"]
        if kind == "emergency_measure":
            return EMERGENCY_MEASURES_BY_ID[upgrade_id]["name"]
        return upgrade_id

    def _advance_upgrade(self, country):
        active = country.active_upgrade
        if not active:
            return
        active["remaining_days"] -= 1
        if active["remaining_days"] > 0:
            return
        country.active_upgrade = None
        kind, upgrade_id = active["kind"], active["id"]
        if kind == "technology":
            result = research(
                country, upgrade_id,
                self.technology_tree_for(country.id), paid=True,
            )
        elif kind == "ideology":
            result = develop_ideology(country, upgrade_id, paid=True)
        elif kind == "emergency_measure":
            if upgrade_id not in EMERGENCY_MEASURES_BY_ID:
                result = (False, "Экстренная мера не найдена")
            elif upgrade_id == "emergency_import_labor_force":
                result = self._resolve_import_labor_force(country)
            elif upgrade_id == "emergency_international_evacuation":
                result = self._resolve_international_evacuation(country)
            else:
                country.emergency_measures.add(upgrade_id)
                result = (
                    True,
                    f"Введена экстренная мера: "
                    f"{EMERGENCY_MEASURES_BY_ID[upgrade_id]['name']}",
                )
        else:
            result = (False, f"Неизвестный тип прокачки: {kind}")
        if result[0]:
            if kind == "technology":
                self._refresh_building_effects()
            self.add_event(result[1], notify=country.id == self.player_id)
        else:
            self.add_event(
                f"Прокачка «{self._upgrade_name(kind, upgrade_id)}» не завершена: "
                f"{result[1]}.",
                notify=country.id == self.player_id,
            )

    def _resolve_import_labor_force(self, country):
        california = self.provinces_by_id.get("usa_admin1_USA-3521")
        if not california or california.owner != "usa":
            return (
                False,
                "Операция отменена: Калифорния больше не находится под контролем США",
            )

        country.emergency_measures.add("emergency_import_labor_force")
        if self.rng.random() < 0.60:
            usa = self.countries["usa"]
            usa.unrest = min(100, usa.unrest + 8)
            usa.stability = max(0, usa.stability - 4)
            self._set_region_owner(
                california, "zombies", kind="province", occupied=False
            )
            self._handle_country_elimination("usa")
            self._update_zombie_scenario_outcome()
            return (
                True,
                "Авария при исследовании заражённых: вспышка в Калифорнии! "
                "Регион перешёл под контроль заражённых; недовольство США +8%, "
                "стабильность −4.",
            )

        self.zombie_readiness_penalty_until = self.absolute_day() + 183
        return (
            True,
            "Исследование завершилось успешно: боеготовность заражённых "
            "снижена на 10% на 183 дня.",
        )

    def _resolve_international_evacuation(self, country):
        country.emergency_measures.add("emergency_international_evacuation")
        if self.rng.random() < 0.5:
            self.international_evacuation_result = "success"
            return (
                True,
                "Международная эвакуация прошла успешно: военная сила всех "
                "стран людей увеличена на 10%.",
            )

        self.international_evacuation_result = "failure"
        survivors = [
            item for item in self.countries.values()
            if item.id != "zombies"
            and not item.is_defeated
            and self.province_count(item.id) > 0
        ]
        affected = []
        for owner in self.rng.sample(survivors, min(7, len(survivors))):
            provinces = [
                province for province in self.provinces
                if province.owner == owner.id
            ]
            if not provinces:
                continue
            province = self.rng.choice(provinces)
            owner.unrest = min(100, owner.unrest + 4)
            owner.stability = max(0, owner.stability - 2)
            self._set_region_owner(
                province, "zombies", kind="province", occupied=False
            )
            if self.province_count(owner.id) == 0:
                self._handle_country_elimination(owner.id)
            affected.append(f"{province.name} ({owner.name})")
        self._update_zombie_scenario_outcome()
        return (
            True,
            "Международная эвакуация сорвалась: заражённые появились в "
            f"{len(affected)} регионах — {', '.join(affected)}.",
        )

    def can_recruit(self, country_id):
        country = self.countries[country_id]
        target_size = self._recruitment_target(country)
        return (
            not country.is_defeated
            and self.absolute_day() >= country.recruitment_ready_day
            and country.army_size < target_size * 0.9
            and country.money >= (400 if country.wars else 550)
        )

    def recruit(self, country_id):
        country = self.countries[country_id]
        if country.is_defeated:
            return False, "Поверженное государство не может пополнять армию"
        if self.absolute_day() < country.recruitment_ready_day:
            return False, "Армия уже пополняется"
        target_size = self._recruitment_target(country)
        if country.army_size >= target_size * 0.9:
            return False, "Потери армии пока невелики"
        cost = 400 if country.wars else 550
        if country.money < cost:
            return False, f"Для пополнения армии нужно {cost} денег"

        reinforcements = min(
            target_size - country.army_size,
            max(1000, int(target_size * (0.12 if country.wars else 0.10))),
        )
        country.money -= cost
        country.army_size += reinforcements
        country.army_readiness = min(100, country.army_readiness + 8)
        country.recruitment_ready_day = self.absolute_day() + (
            30 if country.wars else 60
        )
        message = (
            f"{country.name} пополняет армию на {reinforcements:,} человек "
            f"за ${cost}."
            .replace(",", " ")
        )
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def _recruitment_target(self, country):
        if self.scenario_id == "zombie" and country.id == "zombies":
            return max(1000, int(country.population * 0.12))
        return max(
            1000,
            int(country.population * (0.0015 + country.military / 100000)),
        )

    @staticmethod
    def _queued_division_count(country):
        return sum(
            len(queue) for queue in country.training_queues.values()
        )

    def can_recruit_division(self, country_id, unit_type):
        country = self.countries.get(country_id)
        template = DIVISION_TEMPLATES.get(unit_type)
        queue = country.training_queues.get(unit_type, []) if country else []
        queued_divisions = (
            self._queued_division_count(country) if country else 0
        )
        zombie_horde = (
            self.scenario_id == "zombie" and country_id == "zombies"
        )
        queue_limit = (
            ZOMBIE_DIVISION_QUEUE_LIMIT if zombie_horde else 3
        )
        if (
            not country or country.is_defeated or not template
            or (country.id == "zombies" and not zombie_horde)
            or self.province_count(country_id) <= 0
            or len(queue) >= queue_limit
            or self.absolute_day()
            < country.division_training_ready_days.get(unit_type, 0)
            or not self._division_type_unlocked(country, unit_type)
            or (
                zombie_horde
                and (
                    unit_type != "infantry"
                    or self.division_count(country_id)
                    + queued_divisions
                    >= max(1, math.ceil(self.province_count(country_id) / 2))
                )
            )
           or (
               not zombie_horde
               and self.division_count(country_id)
               + queued_divisions
               >= self.province_count(country_id)
           )
        ):
            return False
        if zombie_horde:
            return True
        if (
            country.money < template["cost"]
            or country.manpower_reserve < template["components"]["manpower"]
        ):
            return False
        return all(
            country.equipment_stock.get(component, 0) >= amount
            for component, amount in template["components"].items()
            if component != "manpower"
        )

    def recruit_division(self, country_id, unit_type):
        country = self.countries.get(country_id)
        template = DIVISION_TEMPLATES.get(unit_type)
        if not country or not template:
            return False, "Тип дивизии не найден"
        zombie_horde = (
            self.scenario_id == "zombie" and country_id == "zombies"
        )
        if zombie_horde:
            if country.is_defeated or self.province_count(country_id) <= 0:
                return False, "Орда не контролирует провинции для подготовки дивизий"
            if unit_type != "infantry":
                return False, "Заражённые могут готовить только орды пехоты"
            if (
                self.division_count(country_id)
                + self._queued_division_count(country)
                >= max(1, math.ceil(self.province_count(country_id) / 2))
            ):
                return False, "Орда уже достигла лимита дивизий для своей территории"
            queue = country.training_queues[unit_type]
            if len(queue) >= ZOMBIE_DIVISION_QUEUE_LIMIT:
                return False, "Очередь заражённых уже заполнена"
            ready_day = country.division_training_ready_days[unit_type]
            if self.absolute_day() < ready_day:
                days = ready_day - self.absolute_day()
                return False, f"Новый вывод орды возможен через {days} дней"

            training_speed = technology_bonuses(
                country.techs
            ).get("division_training_speed", 0)
            training_days = max(
                1,
                math.ceil(
                    ZOMBIE_DIVISION_TRAINING_DAYS
                    / max(0.5, 1 + training_speed)
                ),
            )
            queue.append({
                "unit_type": unit_type,
                "remaining_days": training_days,
            })
            country.division_training_ready_days[unit_type] = (
                self.absolute_day() + ZOMBIE_DIVISION_RECRUITMENT_INTERVAL
            )
            message = (
                "Заражённые формируют новую орду: дивизия появится через "
                f"{training_days} дней."
            )
            self.add_event(message, notify=country_id == self.player_id)
            return True, message

        if (
            country.is_defeated or country.id == "zombies"
            or self.province_count(country_id) <= 0
        ):
            return False, "Государство без территории не может готовить дивизии"
        if not self._division_type_unlocked(country, unit_type):
            return False, "Сначала изучите технологию бронетехники"
        queue = country.training_queues[unit_type]
        if len(queue) >= 3:
            return False, "Очередь подготовки уже заполнена"
        if (
            self.division_count(country_id)
            + self._queued_division_count(country)
            >= self.province_count(country_id)
        ):
            return False, "Для каждой дивизии нужна отдельная провинция"
        ready_day = country.division_training_ready_days[unit_type]
        if self.absolute_day() < ready_day:
            days = ready_day - self.absolute_day()
            return False, f"Новый заказ можно разместить через {days} дней"
        if country.money < template["cost"]:
            return False, f"Для подготовки нужно ${template['cost']}"
        requirements = template["components"]
        if country.manpower_reserve < requirements["manpower"]:
            return False, "Не хватает резерва личного состава"
        for component, amount in requirements.items():
            if component == "manpower":
                continue
            if country.equipment_stock.get(component, 0) < amount:
                return False, (
                    f"Не хватает компонента «{DIVISION_COMPONENT_NAMES[component]}»"
                )

        country.money -= template["cost"]
        country.manpower_reserve -= requirements["manpower"]
        for component, amount in requirements.items():
            if component != "manpower":
                country.equipment_stock[component] -= amount
        training_speed = technology_bonuses(
            country.techs
        ).get("division_training_speed", 0)
        training_days = max(
            1,
            math.ceil(
                template["training_days"]
                / max(0.5, 1 + training_speed)
            ),
        )
        queue.append({
            "unit_type": unit_type,
            "remaining_days": training_days,
        })
        country.division_training_ready_days[unit_type] = (
            self.absolute_day() + 15
        )
        name = self.division_model_name(country_id, unit_type)
        message = (
            f"Начата подготовка «{name}»: завершение через "
            f"{training_days} дней."
        )
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def _produce_military_components(self, country):
        industry = max(
            0.0,
            country.industry + country.building_effects.get("industry", 0),
        )
        military_factories = country.building_effects.get(
            "military_factories", 0
        )
        production = {
            "rifles": industry * 0.8 + military_factories * 1.6,
            "support": industry * 0.08 + military_factories * 0.16,
            "artillery": industry * 0.04 + military_factories * 0.12,
            "tanks": industry * 0.02 + military_factories * 0.1,
            "supplies": military_factories,
        }
        production["supplies"] *= max(
            0,
            1 + technology_bonuses(country.techs).get(
                "supply_output", 0
            ),
        )
        capacities = {
            "rifles": max(1000, industry * 150),
            "support": max(100, industry * 15),
            "artillery": max(50, industry * 8),
            "tanks": max(80, industry * 4),
            "supplies": max(200, military_factories * 365),
        }
        for component, amount in production.items():
            country.equipment_stock[component] = min(
                capacities[component],
                country.equipment_stock.get(component, 0) + amount,
            )
        reserve_cap = max(10000, int(country.population * 0.01))
        country.manpower_reserve = min(
            reserve_cap,
            country.manpower_reserve
            + max(20, int(country.population * 0.000003)),
        )

    def _supplied_province_ids(self, country_id):
        supply_sources = {
            capital_id
            for capital_id in (self.capital_provinces.get(country_id),)
            if (
                capital_id in self.provinces_by_id
                and self.provinces_by_id[capital_id].owner == country_id
            )
        }
        supply_sources.update(
            province.id for province in self._city_provinces_for_country(
                country_id
            )
            if (
                province.buildings.get("military_factory", 0) > 0
                and province.building_damage < 100
            )
        )
        if not supply_sources:
            return set()
        supplied = set(supply_sources)
        queue = list(supply_sources)
        index = 0
        while index < len(queue):
            province_id = queue[index]
            index += 1
            for neighbor_id in self.province_neighbors.get(province_id, ()):
                if neighbor_id in supplied:
                    continue
                neighbor = self.provinces_by_id.get(neighbor_id)
                if neighbor and neighbor.owner == country_id:
                    supplied.add(neighbor_id)
                    queue.append(neighbor_id)
        return supplied

    def _advance_division_supply(self):
        supplied_by_country = {}
        supplies_by_country = {}
        at_war_by_country = {}
        for division_id, stack in list(self.division_stacks.items()):
            country_id = stack.get("country_id")
            country = self.countries.get(country_id)
            if not country or country.is_defeated:
                continue
            winter_resistance = max(
                0,
                min(
                    1,
                    technology_bonuses(country.techs).get(
                        "winter_resistance", 0
                    ),
                ),
            )
            winter_loss = (
                WINTER_SUPPLY_LOSS * (1 - winter_resistance)
                if self.is_winter() else 0
            )
            if country_id not in at_war_by_country:
                at_war_by_country[country_id] = bool(
                    self.wars_for(country_id)
                )
            if not at_war_by_country[country_id]:
                stack["supply"] = min(
                    100.0, stack.get("supply", 100.0) + 20
                )
                stack["in_supply"] = True
                stack["out_of_supply_days"] = 0
                continue
            if country_id not in supplied_by_country:
                supplied_by_country[country_id] = (
                    self._supplied_province_ids(country_id)
                )
                supplies_by_country[country_id] = max(
                    0.0, country.equipment_stock.get("supplies", 0.0)
                )

            province_id = stack.get("province_id")
            in_supply = province_id in supplied_by_country[country_id]
            unit_type = stack.get("unit_type", "infantry")
            demand = DIVISION_SUPPLY_USE.get(unit_type, 1.0) * max(
                0.25,
                1 + technology_bonuses(country.techs).get("supply_use", 0),
            )
            stock = supplies_by_country[country_id]
            if in_supply and stock >= demand:
                supplies_by_country[country_id] = stock - demand
                stack["supply"] = min(
                    100.0, stack.get("supply", 100.0) + 15
                )
                stack["in_supply"] = True
                stack["out_of_supply_days"] = 0
                continue

            stack["in_supply"] = False
            supply_loss = (10 if in_supply else 20) + winter_loss
            stack["supply"] = max(
                0.0, stack.get("supply", 100.0) - supply_loss
            )
            stack["out_of_supply_days"] = (
                stack.get("out_of_supply_days", 0) + 1
            )
            if stack["supply"] <= 0:
                self._damage_division(stack, 1.0 if in_supply else 1.5)
                if stack["strength"] <= 0:
                    del self.division_stacks[division_id]

        for country_id, supplies in supplies_by_country.items():
            country = self.countries.get(country_id)
            if country:
                country.equipment_stock["supplies"] = supplies

    def _replenish_divisions(self, country_id, country_stacks=None):
        country = self.countries.get(country_id)
        if not country:
            return
        if country_stacks is None:
            country_stacks = (
                stack for stack in self.division_stacks.values()
                if stack.get("country_id") == country_id
            )
        for stack in country_stacks:
            if not stack.get("in_supply", True):
                continue
            unit_type = stack.get("unit_type", "infantry")
            template = DIVISION_TEMPLATES.get(unit_type)
            if not template:
                continue
            max_health = self._division_max_health(stack)
            health = max(
                0.0,
                min(
                    max_health,
                    float(stack.get("health", stack.get("strength", 100.0))),
                ),
            )
            if health >= max_health:
                continue
            requirements = template["components"]
            recovery_bonus = technology_bonuses(
                country.techs
            ).get("division_recovery", 0)
            restore_percent = min(
                2.0 * max(0.0, 1 + recovery_bonus),
                max_health - health,
            )
            component_restore_percent = restore_percent / max_health * 100
            for component, amount in requirements.items():
                if amount <= 0:
                    continue
                available = (
                    country.manpower_reserve if component == "manpower"
                    else country.equipment_stock.get(component, 0)
                )
                component_restore_percent = min(
                    component_restore_percent, available / amount * 100
                )
            restore_percent = component_restore_percent * max_health / 100
            if restore_percent <= 0:
                continue

            components = stack.setdefault("components", dict(requirements))
            for component, amount in requirements.items():
                if amount <= 0:
                    continue
                refill = amount * component_restore_percent / 100
                if component == "manpower":
                    country.manpower_reserve -= refill
                else:
                    country.equipment_stock[component] -= refill
                components[component] = min(
                    amount, components.get(component, 0) + refill
                )
            self._set_division_health(stack, health + restore_percent)

    def _division_spawn_province(self, country_id):
        owned = [
            province for province in self.provinces
            if province.owner == country_id
        ]
        if not owned:
            return None
        by_id = {province.id: province for province in owned}
        preferred_id = self.division_spawn_provinces.get(
            country_id, self.capital_provinces.get(country_id)
        )
        preferred = by_id.get(preferred_id)
        if not preferred or preferred_id not in self.city_provinces:
            preferred_id = self.capital_provinces.get(country_id)
            preferred = by_id.get(preferred_id)
        if not preferred or preferred_id not in self.city_provinces:
            preferred = next(
                (
                    province for province in owned
                    if province.id in self.city_provinces
                ),
                owned[0],
            )
        adjacent = sorted(
            (
                by_id[province_id]
                for province_id in self.province_neighbors.get(
                    preferred.id, ()
                )
                if province_id in by_id
            ),
            key=lambda province: (
                math.dist(
                    self._province_center(preferred),
                    self._province_center(province),
                ),
                province.id,
            ),
        )
        city_fallbacks = sorted(
            (
                province for province in owned
                if province.id in self.city_provinces
                and province.id != preferred.id
            ),
            key=lambda province: province.id,
        )
        candidates = [preferred, *adjacent, *city_fallbacks]
        candidates.extend(
            province for province in owned
            if province not in candidates
        )
        occupied = {
            stack.get("province_id")
            for stack in self.division_stacks.values()
        }
        return next(
            (
                province for province in candidates
                if province.id not in occupied
            ),
            None,
        )

    def _advance_division_training(self, country):
        for unit_type, queue in country.training_queues.items():
            self._advance_division_training_queue(country, unit_type, queue)

    def _advance_division_training_queue(self, country, queue_unit_type, queue):
        if not queue:
            return
        order = queue[0]
        order["remaining_days"] -= 1
        if order["remaining_days"] > 0:
            return
        order = queue.pop(0)
        unit_type = order.get("unit_type", queue_unit_type)
        if self.scenario_id == "zombie" and country.id == "zombies":
            owned_provinces = [
                item for item in self.provinces if item.owner == country.id
            ]
            if owned_provinces:
                province = min(
                    owned_provinces,
                    key=lambda item: (
                        len(self.division_ids_at(country.id, item.id)),
                        item.id,
                    ),
                )
                if self.division_ids_at(country.id, province.id):
                    province = next(
                        (
                            item for item in owned_provinces
                            if not self.division_ids_at(country.id, item.id)
                        ),
                        None,
                    )
        else:
            province = self._division_spawn_province(country.id)
        if not province:
            order["remaining_days"] = 1
            queue.insert(0, order)
            return
        country.division_counter += 1
        division_id = f"{country.id}:division:{country.division_counter}"
        self.division_stacks[division_id] = {
            "country_id": country.id,
            "province_id": province.id,
            "target_id": None,
            "unit_type": unit_type,
            "health": 100.0,
            "strength": 100.0,
            "retreats": 0,
            "supply": 100.0,
            "in_supply": True,
            "entrenchment": 0.0,
            "move_cooldown": 0,
            "out_of_supply_days": 0,
            "components": dict(DIVISION_TEMPLATES[unit_type]["components"]),
        }
        message = (
            f"Подготовка завершена: {self.division_model_name(country.id, unit_type)}."
        )
        self.add_event(message, notify=country.id == self.player_id)

    def unrest_relief_cost(self, country_id):
        country = self.countries[country_id]
        return 250 + country.unrest_relief_count * 250

    def reduce_unrest(self, country_id):
        country = self.countries.get(country_id)
        if not country or country.is_defeated:
            return False, "Государство не может проводить внутренние реформы"
        if country.unrest < 2:
            return False, "Недовольство уже ниже 2%"
        cost = self.unrest_relief_cost(country_id)
        if country.money < cost:
            return False, f"Для программы умиротворения нужно ${cost}"
        country.money -= cost
        country.unrest = max(0, country.unrest - 2)
        country.unrest_relief_count += 1
        message = (
            f"{country.name} направляет ${cost} на общественные программы: "
            "недовольство −2%."
        )
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def mobilize(self, country_id):
        country = self.countries[country_id]
        if not country.wars:
            return False, "Мобилизация возможна только во время войны"
        if country.money < 300:
            return False, "Для мобилизации нужно 300 денег"
        if country.war_support >= 90:
            return False, "Поддержка войны уже высока"
        country.money -= 300
        country.war_support = min(100, country.war_support + 12)
        country.military = min(100, country.military + 3)
        country.army_size += max(1000, int(country.population * 0.00015))
        country.army_readiness = min(100, country.army_readiness + 12)
        country.stability = max(0, country.stability - 2)
        message = (
            f"{country.name} проводит мобилизацию: поддержка +12%, "
            "армия и боеготовность увеличены"
        )
        self.add_event(message, notify=country_id == self.player_id)
        return True, message

    def to_dict(self):
        return {
            "player_id": self.player_id, "day": self.day, "year": self.year,
            "scenario_id": self.scenario_id, "scenario_name": self.scenario_name,
            "scenario_outcome": self.scenario_outcome,
            "zombie_breach_ready_day": self.zombie_breach_ready_day,
            "zombie_readiness_penalty_until": self.zombie_readiness_penalty_until,
            "international_evacuation_result": (
                self.international_evacuation_result
            ),
            "auto_skip_news": self.auto_skip_news,
            "decision_events_seen": sorted(self.decision_events_seen),
            "events": self.events,
            "pending_modal_events": self.pending_modal_events,
            "modal_resume_after": self.modal_resume_after,
            "wars": {key: war.to_dict() for key, war in self.wars.items()},
            "war_counter": self.war_counter,
            "division_stacks": self.division_stacks,
            "ships": self.ships,
            "ship_counter": self.ship_counter,
            "construction_queues": self.construction_queues,
            "capital_provinces": self.capital_provinces,
            "division_spawn_provinces": self.division_spawn_provinces,
            "countries": {key: value.to_dict() for key, value in self.countries.items()},
            "regions": [region.to_dict() for region in self.regions],
            "detailed_owners": {region.id: region.owner for region in self.detailed_regions},
            "province_owners": {province.id: province.owner for province in self.provinces},
            "province_buildings": {
                province.id: {
                    "buildings": province.buildings,
                    "damage": province.building_damage,
                }
                for province in self.provinces
                if province.buildings or province.building_damage
            },
            "occupied_provinces": [
                province.id for province in self.provinces if province.occupied
            ],
        }

    @staticmethod
    def _migrate_legacy_danzig_save(data):
        migrated = dict(data)
        saved_countries = {
            country_id: dict(country_data)
            for country_id, country_data in data["countries"].items()
            if country_id != "danzig"
        }
        danzig = data["countries"]["danzig"]
        poland = saved_countries.get("poland")
        if poland:
            for key in ("population", "money", "army_size"):
                poland[key] = poland.get(key, 0) + danzig.get(key, 0)

        def remap_id(value):
            if value == "danzig":
                return "poland"
            if value.startswith("danzig_admin1_"):
                return value.replace("danzig_admin1_", "poland_admin1_", 1)
            if value.startswith("danzig:division:"):
                return value.replace(
                    "danzig:division:", "poland:legacy-division:", 1
                )
            return value

        def remap_references(value):
            if isinstance(value, dict):
                result = {}
                for key, item in value.items():
                    mapped_key = remap_id(key) if isinstance(key, str) else key
                    if mapped_key not in result:
                        result[mapped_key] = remap_references(item)
                return result
            if isinstance(value, list):
                return [remap_references(item) for item in value]
            if isinstance(value, str):
                return remap_id(value)
            return value

        migrated = remap_references(migrated)
        migrated["countries"] = remap_references(saved_countries)
        migrated["regions"] = [
            dict(
                region,
                owner="poland" if region.get("owner") == "danzig"
                else region.get("owner"),
                initial_owner="poland"
                if region.get("initial_owner") == "danzig"
                else region.get("initial_owner"),
                name="Gdańsk"
                if region.get("name") == "Danzig" else region.get("name"),
            )
            for region in data["regions"]
        ]
        return migrated

    def from_dict(self, data):
        self.load_data(data.get("scenario_id", "modern"))
        if (
            self.scenario_id == "ww2"
            and "danzig" in data.get("countries", {})
        ):
            data = self._migrate_legacy_danzig_save(data)
        self.capital_provinces.update(data.get("capital_provinces", {}))
        self.capital_provinces = {
            country_id: self._resolve_province_alias(province_id)
            for country_id, province_id in self.capital_provinces.items()
        }
        self.player_id = data["player_id"]
        self.day = data["day"]
        self.year = data["year"]
        self.scenario_outcome = data.get("scenario_outcome")
        self.zombie_breach_ready_day = data.get("zombie_breach_ready_day", 0)
        self.zombie_readiness_penalty_until = data.get(
            "zombie_readiness_penalty_until", 0
        )
        self.international_evacuation_result = data.get(
            "international_evacuation_result"
        )
        self.auto_skip_news = data.get("auto_skip_news", False)
        self.decision_events_seen = set(
            data.get("decision_events_seen", ())
        )
        self.scenario_name = data.get("scenario_name", self.scenario_name)
        self.events = data.get("events", [])
        self.pending_modal_events = list(data.get("pending_modal_events", ()))
        self.modal_resume_after = bool(data.get("modal_resume_after", False))
        if self.pending_modal_events:
            self.time.paused = True
        self.countries = {}
        for key, country_data in data["countries"].items():
            self.countries[key] = Country.from_dict(country_data)
        for country_id in self.countries:
            self.political_courses_for(country_id)
        legacy_technologies = {
            node["id"]: node for node in LEGACY_TECH_TREE
        }
        current_technology_ids = {node["id"] for node in TECH_TREE}
        for country_id, country in self.countries.items():
            active_upgrade = country.active_upgrade or {}
            migrated_legacy = False
            retained_techs = set()
            refunded_points = 0
            for technology_id in country.techs:
                legacy_id = technology_id
                if self.scenario_id == "ww2" and "__core__" in technology_id:
                    legacy_id = technology_id.partition("__core__")[2]
                if (
                    legacy_id in legacy_technologies
                    and legacy_id not in current_technology_ids
                ):
                    refunded_points += legacy_technologies[legacy_id]["points"]
                    migrated_legacy = True
                elif technology_id == "national_idea":
                    retained_techs.add(NATIONAL_FOUNDATION_ID)
                    migrated_legacy = True
                else:
                    retained_techs.add(technology_id)
            active_technology_id = active_upgrade.get("id")
            active_legacy_id = active_technology_id
            if (
                self.scenario_id == "ww2"
                and "__core__" in str(active_technology_id)
            ):
                active_legacy_id = str(active_technology_id).partition(
                    "__core__"
                )[2]
            if (
                active_upgrade.get("kind") == "technology"
                and active_legacy_id in legacy_technologies
                and active_legacy_id not in current_technology_ids
            ):
                refunded_points += legacy_technologies[
                    active_legacy_id
                ]["points"]
                country.active_upgrade = None
                migrated_legacy = True
            country.techs = retained_techs
            country.research_points += refunded_points
            technology_tree = self.technology_tree_for(country_id)
            valid_technology_ids = {
                node["id"] for node in technology_tree
            }
            country.techs.intersection_update(valid_technology_ids)
            if (
                (migrated_legacy or country.techs or active_upgrade)
                and NATIONAL_FOUNDATION_ID in valid_technology_ids
            ):
                country.techs.add(NATIONAL_FOUNDATION_ID)
            active_upgrade = country.active_upgrade or {}
            if (
                active_upgrade.get("kind") == "technology"
                and active_upgrade.get("id") not in valid_technology_ids
            ):
                country.active_upgrade = None
        for country in self.countries.values():
            active_course = country.active_political_course
            if not active_course:
                continue
            course = COURSES_BY_ID.get(active_course.get("id"))
            if not course:
                continue
            old_total_days = active_course.get(
                "total_days",
                course["days"] // COURSE_DURATION_MULTIPLIER,
            )
            if old_total_days >= course["days"]:
                continue
            elapsed_days = max(
                0,
                old_total_days
                - active_course.get("remaining_days", old_total_days),
            )
            active_course["total_days"] = course["days"]
            active_course["remaining_days"] = max(
                1, course["days"] - elapsed_days
            )
        if self.scenario_id == "zombie":
            for country_id, country in self.countries.items():
                options = self.ideology_options_for(country_id)
                if country.ideology not in options:
                    country.ideology = (
                        "z_horde" if country_id == "zombies" else "z_emergency"
                    )
                    country.ideology_upgrades.clear()
                valid_ideology_upgrades = {
                    node["id"] for node in self.ideology_tree_for(country_id)
                }
                country.ideology_upgrades.intersection_update(
                    valid_ideology_upgrades
                )
                valid_techs = {
                    node["id"] for node in self.technology_tree_for(country_id)
                }
                country.techs.intersection_update(valid_techs)
                valid_courses = {
                    course["id"]
                    for course in self.political_courses_for(country_id)
                }
                country.political_policies.intersection_update(valid_courses)
                country.emergency_measures.intersection_update(
                    EMERGENCY_MEASURES_BY_ID
                )
                if (
                    country.active_political_course
                    and country.active_political_course.get("id") not in valid_courses
                ):
                    country.active_political_course = None
                active_upgrade = country.active_upgrade
                if active_upgrade:
                    upgrade_id = active_upgrade.get("id")
                    valid_active_ids = (
                        {node["id"] for node in self.technology_tree_for(country_id)}
                        if active_upgrade.get("kind") == "technology"
                        else {node["id"] for node in self.ideology_tree_for(country_id)}
                        if active_upgrade.get("kind") == "ideology"
                        else set(EMERGENCY_MEASURES_BY_ID)
                        if active_upgrade.get("kind") == "emergency_measure"
                        else set()
                    )
                    if (
                        upgrade_id not in valid_active_ids
                        or active_upgrade.get("remaining_days", 0) <= 0
                    ):
                        country.active_upgrade = None
        self._normalize_alliances()
        self.regions = [Region(region) for region in data["regions"]]
        self.regions_by_id = {region.id: region for region in self.regions}
        detailed_owners = data.get("detailed_owners", {})
        for region in self.detailed_regions:
            if region.id in detailed_owners:
                region.owner = detailed_owners[region.id]
        province_owners = dict(data.get("province_owners", {}))
        for province_id, owner in tuple(province_owners.items()):
            merged_id = self._resolve_province_alias(province_id)
            if merged_id != province_id:
                province_owners.setdefault(merged_id, owner)
        occupied_provinces = set()
        for province_id in data.get("occupied_provinces", ()):
            merged_id = self._resolve_province_alias(province_id)
            # Keep the surviving parent's state when an old save splits a group.
            if province_id == merged_id or merged_id not in province_owners:
                occupied_provinces.add(merged_id)
        for province in self.provinces:
            if province.id in province_owners:
                province.owner = province_owners[province.id]
            province.occupied = (
                province.id in occupied_provinces
                if "occupied_provinces" in data
                else province.owner != province.initial_owner
            )
        self._restore_legacy_provinces(province_owners)
        self.division_spawn_provinces = {}
        for country_id, province_id in data.get(
            "division_spawn_provinces", {}
        ).items():
            resolved_id = self._resolve_province_alias(province_id)
            province = self.provinces_by_id.get(resolved_id)
            if (
                country_id in self.countries
                and province
                and province.owner == country_id
                and resolved_id in self.city_provinces
            ):
                self.division_spawn_provinces[country_id] = resolved_id
        self._restore_buildings(data.get("province_buildings"))
        self.construction_queues = {}
        for country_id, orders in data.get("construction_queues", {}).items():
            if country_id not in self.countries:
                continue
            valid_orders = []
            for order in orders:
                province_id = self._resolve_province_alias(
                    order.get("province_id")
                )
                if (
                    province_id not in self.provinces_by_id
                    or order.get("kind") not in BUILDING_TYPES
                ):
                    continue
                if (
                    BUILDING_TYPES[order["kind"]].get("factory")
                    and province_id not in self.city_provinces
                ):
                    source = self.provinces_by_id[province_id]
                    city_provinces = self._city_provinces_for_country(
                        country_id
                    )
                    if not city_provinces:
                        continue
                    province_id = min(
                        city_provinces,
                        key=lambda province: (
                            math.dist(
                                self._province_center(source),
                                self._province_center(province),
                            ),
                            province.id,
                        ),
                    ).id
                remaining = max(1, int(order.get("remaining_days", 1)))
                valid_orders.append({
                    "province_id": province_id,
                    "kind": order["kind"],
                    "remaining_days": remaining,
                    "total_days": max(
                        remaining, int(order.get("total_days", remaining))
                    ),
                })
            if valid_orders:
                self.construction_queues[country_id] = valid_orders
        self.wars = {}
        self.war_counter = data.get("war_counter", 0)
        for war_id, war_data in data.get("wars", {}).items():
            self.wars[war_id] = War(war_id, [], [], {}, self.absolute_day(), war_data)
        if not self.wars:
            seen = set()
            for country_id, country in self.countries.items():
                for enemy_id in country.wars:
                    pair = tuple(sorted((country_id, enemy_id)))
                    if pair in seen or enemy_id not in self.countries:
                        continue
                    seen.add(pair)
                    self.war_counter += 1
                    war_id = f"war-{self.absolute_day()}-{self.war_counter}"
                    self.wars[war_id] = War(
                        war_id, [country_id], [enemy_id],
                        {"type": "conquest", "target": enemy_id},
                        self.absolute_day(),
                    )
        self.map_labels = {
            country_id: label for country_id, label in self.map_labels.items()
            if country_id in self.countries
        }
        self._rebuild_territory_counts()
        self._refresh_country_neighbors()
        self.diplomacy = Diplomacy(self)
        self.ai = AISystem(self)
        self.event_system = EventSystem(self)
        for country_id, country in list(self.countries.items()):
            if not country.is_defeated and self.territory_count(country_id) == 0:
                self._handle_country_elimination(country_id)
        self._restore_division_stacks(data.get("division_stacks", {}))
        self._restore_ships(data.get("ships", {}), data.get("ship_counter", 0))

    def _restore_ships(self, saved_ships, saved_counter=0):
        self.ships = {}
        self.ship_counter = max(0, int(saved_counter or 0))
        restored_cargo_ids = set()
        for ship_id, saved_ship in saved_ships.items():
            country_id = saved_ship.get("country_id")
            ship_type = saved_ship.get("type")
            cell_id = saved_ship.get("cell_id")
            if (
                country_id not in self.countries
                or ship_type not in NAVAL_SHIP_TYPES
                or cell_id not in self.sea_cells
            ):
                continue
            cargo = {}
            ship_country = self.countries[country_id]
            capacity = self.ship_capacity(
                ship_country, NAVAL_SHIP_TYPES[ship_type]
            )
            for division_id, saved_stack in saved_ship.get("cargo", {}).items():
                stack = dict(saved_stack)
                province_id = self._resolve_province_alias(
                    stack.get("province_id")
                )
                if (
                    stack.get("country_id") != country_id
                    or province_id not in self.provinces_by_id
                    or division_id in restored_cargo_ids
                    or len(cargo) >= capacity
                ):
                    continue
                stack["province_id"] = province_id
                cargo[division_id] = stack
                restored_cargo_ids.add(division_id)
            self.ships[ship_id] = {
                "id": ship_id,
                "country_id": country_id,
                "type": ship_type,
                "cell_id": cell_id,
                "target_cell_id": (
                    saved_ship.get("target_cell_id")
                    if saved_ship.get("target_cell_id") in self.sea_cells
                    else None
                ),
                "cargo": cargo,
            }
            if isinstance(ship_id, str) and ":ship:" in ship_id:
                try:
                    self.ship_counter = max(
                        self.ship_counter, int(ship_id.rsplit(":ship:", 1)[1])
                    )
                except ValueError:
                    pass
        for ship in self.ships.values():
            for division_id, stack in ship["cargo"].items():
                self.division_stacks.pop(division_id, None)
                self.division_stacks[division_id] = stack
        self._normalize_division_stacks()
        for ship in self.ships.values():
            for division_id in ship["cargo"]:
                ship["cargo"][division_id] = self.division_stacks.pop(
                    division_id
                )

    def _restore_division_stacks(self, saved_stacks):
        self._initialize_division_stacks()
        if not saved_stacks:
            return

        if any("country_id" in stack for stack in saved_stacks.values()):
            initialized_stacks = self.division_stacks
            saved_by_country = {
                stack.get("country_id") for stack in saved_stacks.values()
            }
            remapped_stacks = {}
            for division_id, stack in saved_stacks.items():
                remapped_stack = dict(stack)
                for key in ("province_id", "target_id"):
                    if key in remapped_stack:
                        remapped_stack[key] = self._resolve_province_alias(
                            remapped_stack[key]
                        )
                remapped_stacks[division_id] = remapped_stack
            self.division_stacks = {
                division_id: dict(stack)
                for division_id, stack in remapped_stacks.items()
                if stack.get("country_id") in self.countries
                and stack.get("province_id") in self.provinces_by_id
            }
            self.division_stacks.update({
                division_id: stack
                for division_id, stack in initialized_stacks.items()
                if stack.get("country_id") not in saved_by_country
            })
            self._normalize_division_stacks()
            return

        for country_id, saved in saved_stacks.items():
            division_ids = [
                division_id
                for division_id, stack in self.division_stacks.items()
                if stack.get("country_id") == country_id
            ]
            if not division_ids:
                continue
            first = self.division_stacks[division_ids[0]]
            province_id = self._resolve_province_alias(
                saved.get("province_id")
            )
            if province_id in self.provinces_by_id:
                first["province_id"] = province_id
            target_id = self._resolve_province_alias(
                saved.get("target_id")
            )
            if target_id in self.provinces_by_id:
                first["target_id"] = target_id
        self._normalize_division_stacks()

    def _normalize_division_stacks(self):
        for division_id, stack in list(self.division_stacks.items()):
            unit_type = stack.get("unit_type", "infantry")
            if unit_type not in DIVISION_TEMPLATES:
                unit_type = "infantry"
            stack["unit_type"] = unit_type
            max_health = self._division_max_health(stack)
            health = max(
                0.0,
                min(
                    max_health,
                    float(stack.get(
                        "health", stack.get("strength", max_health)
                    )),
                ),
            )
            self._set_division_health(stack, health)
            stack.setdefault("retreats", 0)
            stack["supply"] = max(
                0.0, min(100.0, float(stack.get("supply", 100.0)))
            )
            stack.setdefault(
                "in_supply", stack.get("out_of_supply_days", 0) == 0
            )
            stack["entrenchment"] = max(
                0.0,
                min(
                    MAX_ENTRENCHMENT,
                    float(stack.get("entrenchment", 0.0)),
                ),
            )
            stack["move_cooldown"] = max(
                0, int(stack.get("move_cooldown", 0))
            )
            stack["out_of_supply_days"] = max(
                0, int(stack.get("out_of_supply_days", 0))
            )
            requirements = DIVISION_TEMPLATES[unit_type]["components"]
            components = stack.get("components")
            if not isinstance(components, dict):
                ratio = max(0, min(100, stack["strength"])) / 100
                components = {
                    component: amount * ratio
                    for component, amount in requirements.items()
                }
                stack["components"] = components
            for component, amount in requirements.items():
                components.setdefault(
                    component,
                    amount * max(0, min(100, stack["strength"])) / 100,
                )
            country = self.countries.get(stack.get("country_id"))
            if country:
                prefix = f"{country.id}:division:"
                if division_id.startswith(prefix):
                    suffix = division_id[len(prefix):]
                    if suffix.isdigit():
                        country.division_counter = max(
                            country.division_counter, int(suffix)
                        )

        occupied = {}
        for division_id, stack in list(self.division_stacks.items()):
            province_id = stack.get("province_id")
            if province_id not in occupied:
                occupied[province_id] = division_id
                continue
            retreat = self._find_division_retreat(
                division_id, province_id
            )
            if retreat:
                stack["province_id"] = retreat.id
                occupied[retreat.id] = division_id
                continue
            del self.division_stacks[division_id]

    def _restore_legacy_provinces(self, province_owners):
        assigned = set()
        for legacy_id, owner in province_owners.items():
            if legacy_id in self.provinces_by_id or owner not in self.countries:
                continue
            match = re.search(r"_province_(-?\d+)_(-?\d+)$", legacy_id)
            if not match:
                continue
            row, column = (int(value) for value in match.groups())
            column_step = math.sqrt(3) * 2.2
            row_step = 1.5 * 2.2
            center = (
                column * column_step + (row % 2) * column_step / 2,
                row * row_step,
            )
            province = self.get_province(center)
            if province and province.id not in assigned:
                self._set_region_owner(
                    province, owner, "province",
                    occupied=owner != province.initial_owner,
                )
                assigned.add(province.id)


def geo_to_map(point):
    longitude, latitude = point
    x = (longitude + 180) * (1280 / 360)
    y = 40 + (90 - latitude) * (640 / 180)
    return x, y


def map_color(country_id):
    index = sum(country_id.encode("utf-8")) % len(MAP_PALETTE)
    return MAP_PALETTE[index]


def simplify_polygon(points, tolerance):
    if len(points) <= 4:
        return points
    tolerance_squared = tolerance * tolerance
    keep = {0, len(points) - 1}
    segments = [(0, len(points) - 1)]
    while segments:
        start, end = segments.pop()
        ax, ay = points[start]
        bx, by = points[end]
        dx, dy = bx - ax, by - ay
        length_squared = dx * dx + dy * dy
        largest_distance = tolerance_squared
        largest_index = None
        for index in range(start + 1, end):
            px, py = points[index]
            if length_squared:
                ratio = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / length_squared))
                closest_x, closest_y = ax + ratio * dx, ay + ratio * dy
                distance = (px - closest_x) ** 2 + (py - closest_y) ** 2
            else:
                distance = (px - ax) ** 2 + (py - ay) ** 2
            if distance > largest_distance:
                largest_distance = distance
                largest_index = index
        if largest_index is not None:
            keep.add(largest_index)
            segments.append((start, largest_index))
            segments.append((largest_index, end))
    result = [points[index] for index in sorted(keep)]
    return result if len(result) >= 4 else points


def point_in_polygon(x, y, points):
    inside = False
    j = len(points) - 1
    for i in range(len(points)):
        xi, yi = points[i]
        xj, yj = points[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside
