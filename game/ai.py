from datetime import date

from .ideology import ideology_branch_locked
from .political_courses import course_available
from .technology import technology_bonuses, technology_branch_locked


WW1_PEACEFUL_PERIOD_END = date(1914, 9, 3)


class AISystem:
    def __init__(self, world):
        self.world = world

    def update(self):
        ids = [
            country_id for country_id, country in self.world.countries.items()
            if country_id != self.world.player_id and not country.is_defeated
        ]
        for country_id in ids:
            country = self.world.countries[country_id]
            rng = self.world.rng
            if country.wars:
                if country.war_support <= 45 and country.money >= 300:
                    self.world.mobilize(country_id)
                if self.world.can_recruit(country_id):
                    self.world.recruit(country_id)
                unit_type = (
                    "armor"
                    if self.world.can_recruit_division(country_id, "armor")
                    else "infantry"
                )
                if self.world.can_recruit_division(country_id, unit_type):
                    self.world.recruit_division(country_id, unit_type)
                if self.world.scenario_id != "zombie":
                    continue
                self._recover_country(country_id)
            else:
                self._recover_country(country_id)
            course_chance = (
                0.05 if self.world.scenario_id == "zombie"
                and country_id == "zombies" else 0.025
            )
            if rng.random() < course_chance:
                options = [
                    course for course in self.world.political_courses_for(country_id)
                    if course_available(self.world, country, course["id"])
                    and not (
                        course.get("partner") == self.world.player_id
                        or country_id == self.world.player_id
                    )
                ]
                if options:
                    priorities = {
                        "expansion": ("military", "production"),
                        "industrial": ("production", "taxes"),
                        "resource": ("taxes", "production"),
                        "balanced": ("stability", "support", "research"),
                    }.get(country.strategy, ("stability", "production"))
                    course = max(
                        options,
                        key=lambda item: sum(
                            item["bonuses"].get(key, 0) for key in priorities
                        ),
                    )
                    self.world.start_political_course(country_id, course["id"])
            research_chance = (
                0.03 if self.world.scenario_id == "zombie"
                and country_id == "zombies" else 0.006
            )
            if rng.random() < research_chance:
                technology_tree = self.world.technology_tree_for(country_id)
                options = [
                    node for node in technology_tree
                    if node["id"] not in country.techs
                    and all(required in country.techs for required in node["requires"])
                    and not technology_branch_locked(
                        country.techs, node["id"], technology_tree
                    )
                ]
                if options:
                    self.world.research_technology(country_id, rng.choice(options)["id"])
            ideology_chance = (
                0.03 if self.world.scenario_id == "zombie"
                and country_id == "zombies" else 0.012
            )
            if country.political_power >= 35 and rng.random() < ideology_chance:
                self._develop_ideology(country_id)

            if not country.wars and rng.random() < 0.025:
                self._conduct_diplomacy(country_id, ids)

            if country.wars:
                continue
            if (
                self.world.scenario_id == "ww1"
                and self.world.absolute_day()
                < WW1_PEACEFUL_PERIOD_END.toordinal()
            ):
                continue
            war_chance = {
                "expansion": 0.0035,
                "balanced": 0.0012,
                "resource": 0.0007,
                "industrial": 0.0007,
                "naval": 0.0007,
            }.get(country.strategy, 0.0007)
            if rng.random() < war_chance:
                target_id = self._choose_war_target(country_id, self.world.countries)
                if target_id:
                    self.world.declare_war(country_id, target_id)

        for war in self.world.active_wars():
            if self._resolve_ai_war_end(war):
                continue
            if (
                war.peace_offer
                and war.peace_offer["recipient"] != self.world.player_id
            ):
                self.world.respond_ai_peace_offer(war)
                if war.status != "active":
                    continue

            losing_side = war.defenders if war.attacker_score >= war.defender_score else war.attackers
            pressured = [
                self.world.countries[country_id]
                for country_id in losing_side
                if country_id != self.world.player_id
                and (
                    self.world.countries[country_id].war_exhaustion >= 68
                    or self.world.countries[country_id].war_support <= 15
                )
            ]
            if pressured and self.world.rng.random() < 0.2:
                offered = self.world.propose_ai_peace(war)
                if offered[0]:
                    continue

            self._resolve_war_operation(war)
            if self.world.pending_modal_events:
                break

    def _resolve_ai_war_end(self, war):
        if war.objective.get("type") == "zombie_outbreak":
            return False
        winners, losers = self.world._winning_sides(war)
        player_in_war = self.world.player_id in war.attackers + war.defenders
        if player_in_war and self.world.player_id in losers:
            return False

        victor_id = max(
            winners,
            key=lambda item: self.world.countries[item].military_strength(self.world),
        )
        loser_id = war.objective.get("target")
        if loser_id not in losers:
            loser_id = max(
                losers,
                key=lambda item: (
                    self.world.countries[item].war_exhaustion,
                    100 - self.world.countries[item].war_support,
                ),
                default=None,
            )
        if (
            loser_id
            and loser_id != self.world.player_id
            and self.world.can_capitulate(war, victor_id)
        ):
            self.world.settle_war(victor_id, loser_id, "capitulation")
            return True

        if player_in_war:
            return False

        absolute_day = self.world.absolute_day()
        stalled_days = absolute_day - war.last_progress_day
        if stalled_days < 240:
            return False
        self.world.settle_war(war.attackers[0], war.defenders[0], "status_quo")
        return True

    def _recover_country(self, country_id):
        country = self.world.countries[country_id]
        absolute_day = self.world.absolute_day()
        if (
            not country.recovery_ready_day
            or absolute_day < country.recovery_ready_day
        ):
            return False

        target_army = max(
            1000,
            int(country.population * (0.0015 + country.military / 100000)),
        )
        if (
            country.army_size < target_army * 0.9
            and self.world.can_recruit(country_id)
        ):
            self.world.recruit(country_id)
            country.recovery_ready_day = absolute_day + 60
            return True

        relief_cost = self.world.unrest_relief_cost(country_id)
        if country.unrest >= 50 and country.money >= relief_cost:
            self.world.reduce_unrest(country_id)
            country.recovery_ready_day = absolute_day + 45
            return True

        if country.stability < 48 and country.money >= 800:
            country.money -= 800
            country.stability = min(100, country.stability + 6)
            country.government_support = min(
                100, country.government_support + 4
            )
            country.unrest = max(0, country.unrest - 3)
            country.recovery_ready_day = absolute_day + 45
            return True

        if country.food < 35:
            priorities = ("farm",)
        elif country.energy < 35:
            priorities = ("power_plant",)
        elif country.industry < 70 or country.strategy == "industrial":
            priorities = ("civil_factory", "military_factory")
        elif country.development < 65:
            priorities = ("infrastructure",)
        elif country.strategy == "naval":
            priorities = ("shipyard", "port")
        else:
            priorities = ("civil_factory", "infrastructure", "farm")
        provinces = [
            province for province in self.world.provinces
            if province.owner == country_id
        ]
        for kind in priorities:
            candidates = [
                province for province in provinces
                if (
                    (
                        kind not in ("civil_factory", "military_factory")
                        or self.world.is_city_province(province.id)
                    )
                    and (
                        kind not in ("port", "shipyard")
                        or self.world.province_sea_cells.get(province.id)
                    )
                )
            ]
            if kind == "shipyard":
                candidates = [
                    province for province in candidates
                    if province.buildings.get("port", 0)
                ]
            candidates.sort(
                key=lambda province: province.buildings.get(kind, 0)
            )
            for province in candidates:
                success, _ = self.world.queue_building(
                    country_id, province.id, kind
                )
                if success:
                    country.recovery_ready_day = absolute_day + 45
                    return True
        return False

    def _develop_ideology(self, country_id):
        country = self.world.countries[country_id]
        priorities = {
            "expansion": ("military", "readiness", "war_support"),
            "naval": ("military", "production", "readiness"),
            "industrial": ("production", "industry", "taxes"),
            "resource": ("production", "taxes", "political_power"),
            "balanced": ("stability", "support", "research", "political_power"),
        }.get(country.strategy, ("stability", "support", "research"))
        options = [
            node for node in self.world.ideology_tree_for(country_id)
            if node["id"] not in country.ideology_upgrades
            and country.political_power >= node["cost"]
            and all(
                required in country.ideology_upgrades
                for required in node["requires"]
            )
            and not ideology_branch_locked(
                country.ideology_upgrades, country.ideology, node["id"]
            )
        ]
        if not options:
            return False
        node = max(
            options,
            key=lambda item: (
                sum(item["bonuses"].get(key, 0) for key in priorities),
                -item["cost"],
            ),
        )
        return self.world.develop_ideology(country_id, node["id"])[0]

    def _resolve_war_operation(self, war):
        absolute_day = self.world.absolute_day()
        zombie_outbreak = war.objective.get("type") == "zombie_outbreak"
        operation_interval = 2 if zombie_outbreak else 3
        if (
            war.last_ai_operation_day is not None
            and absolute_day - war.last_ai_operation_day < operation_interval
        ):
            return

        eligible = [
            country_id
            for side in (war.attackers, war.defenders)
            for country_id in side
            if country_id != self.world.player_id
            and self.world.countries[country_id].money >= 120
        ]
        self.world.rng.shuffle(eligible)
        if not zombie_outbreak:
            participants = set(war.attackers + war.defenders)
            friendly_assignments = {}
            for stack in self.world.division_stacks.values():
                country_id = stack.get("country_id")
                side = (
                    war.side(country_id)
                    if country_id in participants else None
                )
                target_id = stack.get("target_id")
                if side and target_id:
                    assignment_key = (tuple(side), target_id)
                    friendly_assignments[assignment_key] = (
                        friendly_assignments.get(assignment_key, 0) + 1
                    )

            assigned_orders = False
            operation_considered = False
            for country_id in eligible:
                fronts, _ = self.world._front_regions(
                    war.side(country_id), war.enemies(country_id)
                )
                enemy_ids = set(war.enemies(country_id))
                targets = [
                    region for region in fronts
                    if region.owner in enemy_ids
                ]
                if not targets:
                    continue
                operation_considered = True
                target_ids = {region.id for region in targets}
                divisions = [
                    (division_id, stack)
                    for division_id, stack in self.world.division_stacks.items()
                    if stack.get("country_id") == country_id
                ]
                capital_id = self.world.capital_provinces.get(country_id)
                capital = self.world.provinces_by_id.get(capital_id)
                garrison_id = None
                capital_threatened = bool(capital_id) and any(
                    capital_id
                    in self.world.province_neighbors.get(target.id, ())
                    for target in targets
                )
                if (
                    capital and capital.owner == country_id and divisions
                    and (len(divisions) > 1 or capital_threatened)
                ):
                    garrison = next(
                        (
                            (division_id, stack)
                            for division_id, stack in divisions
                            if stack.get("province_id") == capital_id
                        ),
                        None,
                    )
                    if garrison:
                        garrison_id = garrison[0]
                        garrison[1]["target_id"] = None
                    else:
                        capital_center = self.world._province_center(capital)
                        garrison_id, _ = min(
                            divisions,
                            key=lambda item: (
                                (
                                    self.world._province_center(
                                        self.world.provinces_by_id[
                                            item[1]["province_id"]
                                        ]
                                    )[0] - capital_center[0]
                                ) ** 2
                                + (
                                    self.world._province_center(
                                        self.world.provinces_by_id[
                                            item[1]["province_id"]
                                        ]
                                    )[1] - capital_center[1]
                                ) ** 2,
                                item[0],
                            ),
                        )
                        success, _ = self.world.order_divisions(
                            country_id, capital_id, [garrison_id]
                        )
                        if not success:
                            garrison_id = None
                for division_id, stack in divisions:
                    if division_id == garrison_id:
                        continue
                    current_target = stack.get("target_id")
                    assignment_key = (tuple(war.side(country_id)), current_target)
                    if current_target in target_ids:
                        path = self.world.division_path(
                            country_id, stack.get("province_id"), current_target
                        )
                        if len(path) > 1:
                            assigned_orders = True
                            continue
                        friendly_assignments[assignment_key] = max(
                            0, friendly_assignments.get(assignment_key, 1) - 1
                        )
                        stack["target_id"] = None

                    source = self.world.provinces_by_id.get(
                        stack.get("province_id")
                    )
                    if not source:
                        continue
                    source_center = self.world._province_center(source)
                    ordered_targets = sorted(
                        targets,
                        key=lambda region: (
                            friendly_assignments.get(
                                (tuple(war.side(country_id)), region.id), 0
                            ),
                            (
                                source_center[0]
                                - self.world._province_center(region)[0]
                            ) ** 2
                            + (
                                source_center[1]
                                - self.world._province_center(region)[1]
                            ) ** 2,
                            region.id,
                        ),
                    )
                    for target in ordered_targets:
                        if target.id == source.id:
                            continue
                        success, _ = self.world.order_divisions(
                            country_id, target.id, [division_id]
                        )
                        if success:
                            assignment_key = (tuple(war.side(country_id)), target.id)
                            friendly_assignments[assignment_key] = (
                                friendly_assignments.get(assignment_key, 0) + 1
                            )
                            assigned_orders = True
                            break
            if assigned_orders or operation_considered:
                war.last_ai_operation_day = absolute_day
            return

        zombie_operations = 0
        defender_operations = 0
        max_defender_operations = 3
        for country_id in eligible:
            if country_id == "zombies":
                if zombie_operations >= 1:
                    continue
            elif defender_operations >= max_defender_operations:
                continue
            country = self.world.countries[country_id]
            fronts, _ = self.world._front_regions(
                [country_id], war.enemies(country_id)
            )
            if not fronts:
                continue
            front_owners = {region.owner for region in fronts}
            enemies = [
                enemy_id for enemy_id in war.enemies(country_id)
                if enemy_id in front_owners
                and absolute_day >= country.battle_cooldowns.get(enemy_id, 0)
            ]
            if zombie_outbreak:
                self.world.rng.shuffle(enemies)
            elif self.world.player_id in enemies:
                enemies.remove(self.world.player_id)
                enemies.insert(0, self.world.player_id)
            for enemy_id in enemies:
                success, _ = self.world.resolve_conflict(
                    country_id, enemy_id,
                    cooldown_days=(
                        2 if zombie_outbreak and country_id == "zombies" else 3
                    ),
                )
                if success:
                    if country_id == "zombies":
                        zombie_operations += 1
                    else:
                        defender_operations += 1
                    break
        if zombie_operations or defender_operations:
            war.last_ai_operation_day = absolute_day

    def _conduct_diplomacy(self, country_id, candidate_ids):
        country = self.world.countries[country_id]
        partners = [
            self.world.countries[other_id]
            for other_id in candidate_ids
            if other_id != country_id
            and not self.world.countries[other_id].is_defeated
            and not country.wars
            and not self.world.countries[other_id].wars
            and other_id not in country.truce_until
            and country.id not in self.world.countries[other_id].truce_until
        ]
        if not partners:
            return False

        partners.sort(
            key=lambda partner: (
                country.relations.get(partner.id, 0),
                partner.relations.get(country_id, 0),
            ),
            reverse=True,
        )
        for partner in partners:
            if (
                not country.alliance
                and not partner.alliance
                and country.relations.get(partner.id, 0) >= 45
                and partner.relations.get(country_id, 0) >= 20
                and country_id != self.world.player_id
                and partner.id != self.world.player_id
            ):
                return self.world.diplomacy.form_alliance(country_id, partner.id)[0]

        partner = next(
            (
                item for item in partners
                if country.relations.get(item.id, 0) < 100
            ),
            None,
        )
        if partner:
            return self.world.diplomacy.improve(country_id, partner.id)[0]
        return False

    def _choose_war_target(self, country_id, candidates):
        country = self.world.countries[country_id]
        if (
            country.is_defeated or country.wars or country.money < 1200 or country.stability < 55
            or country.war_support < 55 or country.military < 35
        ):
            return None
        neighbors = self.world.country_neighbors.get(country_id, ())
        targets = []
        strength = country.military_strength(self.world)
        relation_limit, strength_ratio = {
            "expansion": (25, 0.82),
            "balanced": (-5, 1.0),
            "resource": (-10, 1.05),
            "industrial": (-10, 1.05),
            "naval": (-8, 1.05),
        }.get(country.strategy, (-10, 1.05))
        for target_id in neighbors:
            if target_id not in candidates or target_id == country_id:
                continue
            target = self.world.countries[target_id]
            relation = country.relations.get(target_id, 0)
            if (
                target.is_defeated or target.wars or relation > relation_limit
                or target_id in country.truce_until
                or target_id in target.truce_until
                or target.alliance == country_id
            ):
                continue
            if strength < target.military_strength(self.world) * strength_ratio:
                continue
            deterrence = technology_bonuses(
                target.techs
            ).get("war_deterrence", 0)
            if target.was_aggressor:
                deterrence *= 0.5
            deterrence = max(0, min(0.75, deterrence))
            if deterrence and self.world.rng.random() < deterrence:
                continue
            targets.append((relation, target_id))
        return min(targets)[1] if targets else None
