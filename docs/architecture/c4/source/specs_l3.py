"""RepRise C4 Level 3: one overview of the Backend API plus one view per component."""
from specs_l12 import USER, TRAINER, ADMIN, STRIPE, MAIL

API = dict(name='Backend API', type='[Container: ASP.NET Core, C#]')
WEB = dict(id='web', kind='web', name='Web application', tech='React, TypeScript',
           desc='Role-specific screens for users, trainers and administrators.')
DB = dict(id='db', kind='db', name='Application database', tech='SQL Server / Azure SQL',
          desc='EF Core. Module-owned records.')

C = {
    'auth': dict(id='auth', kind='component', name='Auth',
                 desc='Sign-up, sign-in, sign-out and password management. Checks the session and role on every protected request.'),
    'account': dict(id='account', kind='component', name='Account',
                    desc='Membership plans and their benefits, paid provisioning, upgrades, downgrades and renewals, statements and payment history.'),
    'financial': dict(id='financial', kind='component', name='Financial',
                      desc='Stripe integration: Checkout, signed webhooks, verified subscription and payment state.'),
    'coaching': dict(id='coaching', kind='component', name='Coaching',
                     desc='Trainer profiles and matching, calendar sessions, programs, nutrition plans, progress, check-ins and allowances.'),
    'email': dict(id='email', kind='component', name='Email',
                  desc='Turns account, subscription and coaching notices into delivery requests for the email provider.'),
    'audit': dict(id='audit', kind='component', name='Audit Log',
                  desc='Records create, update and delete events from every component; administrators review them.'),
}


def comps(*ids, focus=None):
    out = []
    for i in ids:
        n = dict(C[i])
        if i == focus:
            n['focus'] = True
        out.append(n)
    return out


AUDIT_EDGE = lambda src: dict(src=src, dst='audit', label='Audit events', tech='in-process', style='audit')
LEGEND_FOCUS = 'focus:Component this view is about'
LEGEND_BOUNDARY = 'boundary:Container boundary'

OVERVIEW = dict(
    title='RepRise — Backend API components',
    subtitle='C4 Level 3 · Component diagram for the Backend API: every component, who reaches it and how they work together',
    nodes=[dict(USER), dict(TRAINER), dict(ADMIN), dict(WEB)] + comps('auth', 'account', 'coaching', 'financial', 'email', 'audit')
          + [dict(DB), dict(STRIPE), dict(MAIL)],
    clusters=[dict(id='api', nodes=['auth', 'account', 'coaching', 'financial', 'email', 'audit'], **API)],
    ranks=[['user', 'trainer', 'admin'], ['auth', 'account', 'coaching'], ['financial', 'email'], ['stripe', 'audit', 'mail']],
    order=[['user', 'trainer', 'admin'], ['auth', 'account', 'coaching'], ['financial', 'email'], ['stripe', 'audit', 'mail']],
    edges=[
        dict(src='user', dst='web', label='Membership and billing, picking a trainer, sessions, programs, workouts, check-ins', lw=170),
        dict(src='trainer', dst='web', label='Profile and availability, sessions, programs, nutrition plans, check-in replies', lw=170),
        dict(src='admin', dst='web', label='Trainer approval, plans, reassignments, trainer pay report, support, audit review', lw=170),
        dict(src='web', dst='auth', label='Sign-up, sign-in, sign-out, password', tech='JSON/HTTPS'),
        dict(src='web', dst='account', label='Plans, membership changes, statements', tech='JSON/HTTPS'),
        dict(src='web', dst='coaching', label='Trainer list, sessions, programs, nutrition plans, progress, check-ins', tech='JSON/HTTPS'),
        dict(src='web', dst='audit', label='Audit review (administrators)', tech='JSON/HTTPS'),
        dict(src='account', dst='financial', label='Starts Checkout and subscription changes', tech='in-process'),
        dict(src='financial', dst='account', label='Applies verified subscription state; reports expired Checkout', tech='in-process', flip=True),
        dict(src='coaching', dst='account', label='Checks plan benefits', tech='in-process'),
        dict(src='account', dst='coaching', label='Holds, activates or releases the chosen trainer\u2019s spot', tech='in-process', constraint=False),
        dict(src='financial', dst='email', label='Subscription notices', tech='in-process'),
        dict(src='coaching', dst='email', label='Coaching notices (bookings, check-ins)', tech='in-process'),
        AUDIT_EDGE('auth'), AUDIT_EDGE('account'), AUDIT_EDGE('financial'), AUDIT_EDGE('coaching'), AUDIT_EDGE('email'),
        dict(src='financial', dst='stripe', label='Creates Checkout sessions, manages subscriptions', tech='HTTPS'),
        dict(src='stripe', dst='financial', label='Sends signed webhooks', tech='HTTPS', flip=True),
        dict(src='email', dst='mail', label='Sends emails', tech='HTTPS'),
        dict(src='audit', dst='db', label='Every component reads and writes only its own records', tech='EF Core, SQL', ltail='api', lw=200),
    ],
    legend_extra=[LEGEND_BOUNDARY],
    notes=['Auth checks the session and role before any other component handles a request. Trainers can only reach their assigned clients.',
           'Sign-up with a trainer: Account holds the chosen trainer\u2019s spot in Coaching, then starts Checkout through Financial. '
           'When Stripe confirms payment, Account activates the membership and the spot; if Checkout expires, the spot is released.',
           'To be decided: which component approves trainer accounts, and which component sends account notifications (sign-up, password).'],
)


def focus_view(cid, title, persons, person_edges, web_label, others, edges, notes, externals=(), extra_nodes=(), use_web=True):
    nodes = [dict(p) for p in persons] + ([dict(WEB)] if use_web else []) + comps(cid, *others, focus=cid) + [dict(DB)] + [dict(x) for x in externals] + list(extra_nodes)
    e = list(person_edges)
    if use_web:
        e.append(dict(src='web', dst=cid, label=web_label, tech='JSON/HTTPS'))
    e += edges
    pr = [p['id'] for p in persons]
    return dict(
        title=f'RepRise — {title} component',
        subtitle=f'C4 Level 3 · Component view for {title}: who uses it, why, and what it works with',
        nodes=nodes,
        clusters=[dict(id='api', nodes=[cid, *others], **API)],
        ranks=[pr] if len(pr) > 1 else [],
        order=[pr] if len(pr) > 1 else [],
        edges=e,
        legend_extra=[LEGEND_BOUNDARY, LEGEND_FOCUS],
        notes=notes,
    )


AUTH = focus_view(
    'auth', 'Auth', [USER, TRAINER, ADMIN],
    [dict(src='user', dst='web', label='Signs up, signs in and out, changes password', lw=160),
     dict(src='trainer', dst='web', label='Signs in with an approved trainer account', lw=160),
     dict(src='admin', dst='web', label='Signs in with an administrator account', lw=160)],
    'Sign-up, sign-in, sign-out, password requests', ['audit'],
    [AUDIT_EDGE('auth'),
     dict(src='auth', dst='db', label='Users, roles and sessions', tech='EF Core, SQL')],
    ['Every protected request (Account, Coaching, Audit Log screens) first passes Auth’s session and role check. '
     'Unauthenticated callers get 401; signed-in users without the role get 403.',
     'To be decided: which component owns trainer approval (Auth roles or Account).'])

ACCOUNT = focus_view(
    'account', 'Account', [USER, ADMIN],
    [dict(src='user', dst='web', label='Chooses a membership and a trainer; views statements and payment history; upgrades, downgrades, renews or cancels', lw=200),
     dict(src='admin', dst='web', label='Manages plans and their benefits (session length, Premium extras); handles support exceptions', lw=190)],
    'Plan and membership requests', ['financial', 'coaching', 'audit'],
    [dict(src='account', dst='financial', label='Starts Checkout with the server-selected plan; requests subscription changes', tech='in-process', lw=190),
     dict(src='financial', dst='account', label='Applies verified subscription state (provisions, renews, changes benefits); reports expired Checkout', tech='in-process', flip=True, lw=200),
     dict(src='coaching', dst='account', label='Reads the user’s benefits before coaching actions', tech='in-process', flip=True),
     dict(src='account', dst='coaching', label='Holds the chosen trainer’s spot before Checkout; activates or releases it afterwards', tech='in-process', lw=190),
     AUDIT_EDGE('account'),
     dict(src='account', dst='db', label='Plans, memberships, benefits, statements', tech='EF Core, SQL')],
    ['Billing history, statements, account security and cancellation stay available whatever the membership level. '
     'Benefits change only from verified subscription state, never from the Checkout return page.',
     'To be decided: overdue-payment and cancellation rules, the defined process for billing corrections, and membership statuses beyond Pending and Active.'])

FINANCIAL = focus_view(
    'financial', 'Financial', [USER],
    [dict(src='user', dst='web', label='Starts payment from the membership screen; sees provisioning progress on the return page', lw=190),
     dict(src='user', dst='stripe', label='Enters card details on the hosted Checkout page', tech='HTTPS', lw=170)],
    'Membership request', ['account', 'email', 'audit'],
    [dict(src='account', dst='financial', label='Starts Checkout', tech='in-process'),
     dict(src='financial', dst='stripe', label='Creates Checkout sessions (server-selected plan, stable request identity); manages subscriptions', tech='HTTPS', lw=200),
     dict(src='stripe', dst='financial', label='Sends signed payment, subscription and Checkout-expired events', tech='Webhook, HTTPS', flip=True, lw=180),
     dict(src='financial', dst='account', label='Applies verified subscription state; reports expired Checkout', tech='in-process', flip=True, lw=180),
     dict(src='financial', dst='email', label='Subscription notices', tech='in-process'),
     AUDIT_EDGE('financial'),
     dict(src='financial', dst='db', label='Checkout requests, webhook event receipts, verified subscription state', tech='EF Core, SQL', lw=190)],
    ['No person calls Financial directly: users reach it through Account, and Stripe through webhooks. Only a verified webhook confirms payment; '
     'retries and repeated events must not create duplicate access.'],
    externals=[STRIPE])
FINANCIAL['edges'][2] = dict(src='web', dst='account', label='Membership request', tech='JSON/HTTPS')

COACHING = focus_view(
    'coaching', 'Coaching', [USER, TRAINER, ADMIN],
    [dict(src='user', dst='web', label='Picks a trainer with room; books sessions; follows programs and (Premium) a nutrition plan; logs workouts; '
                                       'submits check-ins (Premium)', lw=200),
     dict(src='trainer', dst='web', label='Sets profile, client limit and availability; runs sessions; publishes programs; writes nutrition plans; '
                                          'replies to check-ins', lw=200),
     dict(src='admin', dst='web', label='Reassigns trainers when asked; reviews the monthly trainer pay report', lw=170)],
    'Trainer, session, program, nutrition, progress and check-in requests', ['account', 'email', 'audit'],
    [dict(src='coaching', dst='account', label='Checks plan benefits (session length, Premium extras)', tech='in-process', lw=170),
     dict(src='account', dst='coaching', label='Holds, activates or releases the chosen trainer’s spot', tech='in-process', flip=True, lw=170),
     dict(src='coaching', dst='email', label='Coaching notices (bookings, check-ins)', tech='in-process'),
     AUDIT_EDGE('coaching'),
     dict(src='coaching', dst='db', label='Profiles, availability, assignments, sessions, programs, nutrition plans, completions, check-ins, allowances',
          tech='EF Core, SQL', lw=210)],
    ['Trainers only see their own clients. A trainer is listed only while they are approved and below their client limit. '
     'Session length comes from the member’s plan: 25 minutes on Base, 45 on Premium.',
     'To be decided: sessions per month, cancellation and no-show rules, and check-ins per month.'])

EMAIL = focus_view(
    'email', 'Email', [USER], [], '', ['financial', 'coaching', 'audit'],
    [dict(src='financial', dst='email', label='Subscription notices', tech='in-process'),
     dict(src='coaching', dst='email', label='Coaching notices (bookings, check-ins)', tech='in-process'),
     dict(src='email', dst='mail', label='Sends emails', tech='HTTPS'),
     dict(src='mail', dst='user', label='Delivers account, subscription and coaching emails to', flip=True, lw=170),
     AUDIT_EDGE('email'),
     dict(src='email', dst='db', label='Delivery requests', tech='EF Core, SQL')],
    ['No person uses Email directly; other components ask it to send notices.',
     'To be decided: which component sends account notifications (sign-up, password), which provider is used, and what happens when delivery fails.'],
    externals=[MAIL], use_web=False)

AUDIT = focus_view(
    'audit', 'Audit Log', [ADMIN],
    [dict(src='admin', dst='web', label='Reviews audit records', lw=150)],
    'Audit search', ['auth', 'account', 'financial', 'coaching', 'email'],
    [AUDIT_EDGE('auth'), AUDIT_EDGE('account'), AUDIT_EDGE('financial'), AUDIT_EDGE('coaching'), AUDIT_EDGE('email'),
     dict(src='audit', dst='db', label='Audit events', tech='EF Core, SQL')],
    ['Every component records its create, update and delete events here.',
     'To be decided: what each record holds, how long records are kept, and whether they can never be changed (append-only).'])

SPECS = [('03-L3-0-backend-components', OVERVIEW), ('04-L3-1-auth', AUTH), ('05-L3-2-account', ACCOUNT),
         ('06-L3-3-financial', FINANCIAL), ('07-L3-4-coaching', COACHING), ('08-L3-5-email', EMAIL), ('09-L3-6-audit-log', AUDIT)]
