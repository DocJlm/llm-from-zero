"""Original finite bilingual notice renderers. Never imported by scorer or inference."""
ACTORS_EN={'member':'members','guest':'guests','staff':'staff'}
ACTORS_ZH={'member':'会员','guest':'访客','staff':'工作人员'}
ACTIONS_ZH={'reserve':'预约','renew':'续期','confirm':'确认','cancel':'取消'}
NOUNS_EN={'access':('account access','account permission'),'pass':('entry pass','admission pass'),'locker':('storage locker','storage compartment'),'desk':('study desk','study seat')}
NOUNS_ZH={'access':('账号权限','账户权限'),'pass':('通行证','入场证'),'locker':('寄存柜','储物柜'),'desk':('自习桌','学习席位')}
TERMS_EN={'access':'account entitlement','pass':'entry credential','locker':'locker unit','desk':'desk place'}
TERMS_ZH={'access':'访问许可','pass':'入场凭证','locker':'储物格','desk':'学习位'}
CONTEXT={
 'access':{'en':'This notice concerns online account access.','zh':'这是关于线上账号权限的通知。'},
 'pass':{'en':'This notice concerns a physical entry pass.','zh':'这是关于实体通行证的通知。'},
 'locker':{'en':'This notice concerns a storage locker.','zh':'这是关于物品寄存柜的通知。'},
 'desk':{'en':'This notice concerns a study desk.','zh':'这是关于自习桌的通知。'}}

def object_text(ast,lang,variant=0,terminology=False,ambiguous=False):
    if ambiguous:return ('pass' if ast['object'] in {'access','pass'} else 'slot') if lang=='en' else ('凭证' if ast['object'] in {'access','pass'} else '位置')
    if terminology:return (TERMS_EN if lang=='en' else TERMS_ZH)[ast['object']]
    return (NOUNS_EN if lang=='en' else NOUNS_ZH)[ast['object']][variant]

def render_en(ast,variant=0,terminology=False,ambiguous=False):
    actor=ACTORS_EN[ast['actor']];noun=object_text(ast,'en',variant,terminology,ambiguous)
    condition={'none':'','before':' This rule applies only before the deadline.','verified':' This rule applies only after identity verification.','both':' This rule applies only before the deadline and after identity verification.'}[ast['condition']]
    unit=ast['unit'][:-1] if ast['quantity']==1 else ast['unit']
    if variant==0:
        permission='may' if ast['allowed'] else 'must not'
        return f"{actor.capitalize()} {permission} {ast['action']} the {noun} {ast['object_id']} within {ast['quantity']} {unit}.{condition}"
    permission='are allowed to' if ast['allowed'] else 'are not allowed to'
    return f"Within {ast['quantity']} {unit}, {actor} {permission} {ast['action']} the {noun} {ast['object_id']}.{condition}"

def render_zh(ast,variant=0,terminology=False,ambiguous=False):
    actor=ACTORS_ZH[ast['actor']];action=ACTIONS_ZH[ast['action']];noun=object_text(ast,'zh',variant,terminology,ambiguous)
    unit={'hours':'小时','days':'天'}[ast['unit']]
    condition={'none':'','before':'本规则仅在截止时间前适用。','verified':'本规则仅在身份核验后适用。','both':'本规则仅在截止时间前并在身份核验后适用。'}[ast['condition']]
    if variant==0:
        permission='可以' if ast['allowed'] else '不得'
        return f"{actor}{permission}在{ast['quantity']}{unit}内{action}{noun}{ast['object_id']}。{condition}"
    permission='允许' if ast['allowed'] else '禁止'
    return f"在{ast['quantity']}{unit}内，{permission}{actor}{action}{noun}{ast['object_id']}。{condition}"

def render(ast,lang,variant=0,terminology=False,ambiguous=False):
    return (render_en if lang=='en' else render_zh)(ast,variant,terminology,ambiguous)
