from otree.api import *
import random

doc = """
Dictator game with third player punisher, multiple rounds, treatment/control, and random round payoff
"""

class C(BaseConstants):
    NAME_IN_URL = 'dictator_multi_round'
    PLAYERS_PER_GROUP = 3
    NUM_ROUNDS = 3  
    ENDOWMENT = cu(100)
    
    # Treatment conditions
    TREATMENT = "treatment"  # Shows amount GIVEN to player 2
    CONTROL = "control"      # Shows amount KEPT by dictator


class Subsession(BaseSubsession):
    def creating_session(self):
        # Randomly assign treatment-control to each group
        if self.round_number == 1:
            for group in self.get_groups():
                # True for treatment, False for control
                group.treatment_group = random.choice([True, False])
        else:
            # Keep the same assignment
            for group in self.get_groups():
                previous_group = group.in_round(1)
                group.treatment_group = previous_group.treatment_group


class Group(BaseGroup):
    kept = models.CurrencyField(
        doc="""Amount dictator decided to keep for himself""",
        min=0,
        max=C.ENDOWMENT,
        label="I will keep",
    )
    
    punish_decision = models.BooleanField(
        choices=[
            [True, 'Yes, I want to punish the dictator'],
            [False, 'No, I will not punish']
        ],
        label="Do you want to punish the dictator?",
        widget=widgets.RadioSelect,
    )
    
    treatment_group = models.BooleanField(initial=False)  # True = treatment, False = control


class Player(BasePlayer):
    received_amount = models.CurrencyField(initial=0)
    round_payoff = models.CurrencyField(initial=0)  # Store payoff for each round


def set_payoffs(group: Group):
    p1 = group.get_player_by_id(1)  # Dictator
    p2 = group.get_player_by_id(2)  # Receiver
    p3 = group.get_player_by_id(3)  # Punisher
    
    p1.round_payoff = group.kept
    p2.round_payoff = C.ENDOWMENT - group.kept
    
    p2.received_amount = C.ENDOWMENT - group.kept
    
    # Apply punishment if chosen
    if group.punish_decision:
        p1.round_payoff = 0
        p2.round_payoff = 0
        p3.round_payoff = 0
    else:
        p3.round_payoff = 0
    
    # Store in regular payoff field
    p1.payoff = p1.round_payoff
    p2.payoff = p2.round_payoff
    p3.payoff = p3.round_payoff


def set_final_payoffs(subsession: Subsession):
    # Randomly select one round for final payoff
    for player in subsession.get_players():
        selected_round = random.randint(1, C.NUM_ROUNDS)
        player_in_selected_round = player.in_round(selected_round)
        player.payoff = player_in_selected_round.round_payoff
        player.selected_round = selected_round


# PAGES
class Introduction(Page):
    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            num_rounds=C.NUM_ROUNDS,
            current_round=player.round_number,
            endowment=C.ENDOWMENT
        )


class Offer(Page):
    form_model = 'group'
    form_fields = ['kept']

    @staticmethod
    def is_displayed(player: Player):
        return player.id_in_group == 1
    
    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            round_number=player.round_number,
            num_rounds=C.NUM_ROUNDS
        )


class WaitForPunisher(WaitPage):
    pass


class PunishmentPage(Page):
    form_model = 'group'
    form_fields = ['punish_decision']
    
    @staticmethod
    def is_displayed(player: Player):
        return player.id_in_group == 3
    
    @staticmethod
    def vars_for_template(player: Player):
        group = player.group
        transferred = C.ENDOWMENT - group.kept
        dictator_kept = group.kept
        
        # Show DIFFERENT information based on treatment/control
        if group.treatment_group:
            # TREATMENT: Shows how much was GIVEN to player 2
            info_type = "treatment"
            info_message = f"The dictator GAVE {transferred} to Player 2"
            shown_amount = transferred
        else:
            # CONTROL: Shows how much was KEPT by dictator
            info_type = "control"
            info_message = f"The dictator KEPT {dictator_kept} for themselves"
            shown_amount = dictator_kept
        
        return dict(
            transferred_amount=transferred,
            dictator_kept=dictator_kept,
            info_type=info_type,
            info_message=info_message,
            shown_amount=shown_amount,
            round_number=player.round_number,
            is_treatment=group.treatment_group
        )


class ResultsWaitPage(WaitPage):
    after_all_players_arrive = set_payoffs


class RoundResults(Page):
    @staticmethod
    def vars_for_template(player: Player):
        group = player.group
        dictator = group.get_player_by_id(1)
        receiver = group.get_player_by_id(2)
        punisher = group.get_player_by_id(3)
        
        return dict(
            offer=C.ENDOWMENT - group.kept,
            dictator_kept=group.kept,
            was_punished=group.punish_decision,
            dictator_payoff=dictator.round_payoff,
            receiver_payoff=receiver.round_payoff,
            punisher_payoff=punisher.round_payoff,
            round_number=player.round_number,
            num_rounds=C.NUM_ROUNDS,
            is_last_round=player.round_number == C.NUM_ROUNDS
        )


class Results(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS
    
    @staticmethod
    def vars_for_template(player: Player):
        # Randomly select one round
        selected_round = random.randint(1, C.NUM_ROUNDS)
        
        # Get data from that round
        player_in_round = player.in_round(selected_round)
        group_in_round = player_in_round.group
        
        # Calculate final payoff
        final_payoff = player_in_round.round_payoff
        player.payoff = final_payoff
        
        return dict(
            selected_round=selected_round,
            final_payoff=final_payoff,
            was_punished_in_selected=group_in_round.punish_decision,
            offer_in_selected=C.ENDOWMENT - group_in_round.kept
        )


def custom_export(players):
    yield ['participant_code', 'round_number', 'treatment_group', 'role', 'kept', 'punish_decision', 'round_payoff', 'final_payoff']
    for player in players:
        for round_num in range(1, C.NUM_ROUNDS + 1):
            p = player.in_round(round_num)
            yield [
                player.participant.code,
                round_num,
                'Treatment' if p.group.treatment_group else 'Control',
                f'Player {p.id_in_group}',
                p.group.kept if p.id_in_group == 1 else '',
                p.group.punish_decision if p.id_in_group == 3 else '',
                p.round_payoff,
                player.payoff if round_num == C.NUM_ROUNDS else ''
            ]


page_sequence = [
    Introduction,
    Offer,
    WaitForPunisher,
    PunishmentPage,
    ResultsWaitPage,
    RoundResults,
    Results
]