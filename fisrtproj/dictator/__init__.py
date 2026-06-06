from otree.api import *



doc = """
One player decides how to divide a certain amount between himself and the other
player.
See: Kahneman, Daniel, Jack L. Knetsch, and Richard H. Thaler. "Fairness
and the assumptions of economics." Journal of business (1986):
S285-S300.
"""


class C(BaseConstants):
    NAME_IN_URL = 'dictator'
    PLAYERS_PER_GROUP = 3
    NUM_ROUNDS = 1
    # Initial amount allocated to the dictator
    ENDOWMENT = cu(100)


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    kept = models.CurrencyField(
        doc="""Amount dictator decided to keep for himself""",
        min=0,
        max=C.ENDOWMENT,
        label="I will keep",
    )

    punish_decision = models.BooleanField(
        choices=[
            [True, 'I do you want to punish dictator'],
            [False, 'No, I dont']
        ],
        label="Do you want to punish dictator?",
        widget=widgets.RadioSelect,
    )


class Player(BasePlayer):
    received_amount = models.CurrencyField(initial=0)


# FUNCTIONS
def set_payoffs(group: Group):
    p1 = group.get_player_by_id(1)  # Диктатор
    p2 = group.get_player_by_id(2)  # Получатель
    p3 = group.get_player_by_id(3)  # Наказывающий
    
    p1.payoff = group.kept
    p2.payoff = C.ENDOWMENT - group.kept
    
    p2.received_amount = C.ENDOWMENT - group.kept
    
    if group.punish_decision:
        p1.payoff = 0
        p2.payoff = 0
        p3.payoff = 0

# PAGES
class Introduction(Page):
    pass


class Offer(Page):
    form_model = 'group'
    form_fields = ['kept']

    @staticmethod
    def is_displayed(player: Player):
        return player.id_in_group == 1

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
        return dict(
            transferred_amount=transferred,
            dictator_kept=group.kept
        )

class ResultsWaitPage(WaitPage):
    after_all_players_arrive = set_payoffs


class Results(Page):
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
            dictator_payoff=dictator.payoff,
            receiver_payoff=receiver.payoff,
            punisher_payoff=punisher.payoff
        )


page_sequence = [Introduction, Offer, WaitForPunisher, PunishmentPage, ResultsWaitPage, Results]
