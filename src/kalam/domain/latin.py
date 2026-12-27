STOPWORDS = frozenset(
    """
    a an the and or but if so as at by for from in into of on onto to with without up out off over
    is are was were be been being am do does did done have has had having will would can could should may might
    i me my we us our you your he him his she her it its they them their this that these those there here
    not no yes ok okay just very really actually like what when where who why how which than then also
    s t m d ll re ve don doesn didn isn aren wasn weren haven hasn won wouldn couldn shouldn
    en de el la le les un une des du et van het een der die das und ist nicht
    """.split()
)

MIN_TERM_LENGTH = 2


def is_term(token: str) -> bool:
    return len(token) >= MIN_TERM_LENGTH and token not in STOPWORDS
