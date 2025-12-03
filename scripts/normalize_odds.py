from app.utils.normalize_odds import remove_vig_proportional, remove_vig_shin
def demo():
    odds=[1.95,3.4,4.2]
    print('Proportional:', remove_vig_proportional(odds))
    print('Shin:', remove_vig_shin(odds))
if __name__=='__main__':
    demo()
