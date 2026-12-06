"""RepRise C4 Levels 1 and 2."""

USER = dict(id='user', kind='person', name='User (fitness client)',
            desc='Buys a Base or Premium membership, picks a trainer, follows trainer-written programs, logs workouts and trains with their trainer.')
TRAINER = dict(id='trainer', kind='person', name='Trainer',
               desc='Approved by the administrator. Coaches clients through programs and calendar sessions; Premium clients also get check-ins and nutrition plans.')
ADMIN = dict(id='admin', kind='person', name='Administrator',
             desc='RepRise staff. Approves trainers, manages plans, reassigns trainers, pays trainers, handles support.')
STRIPE = dict(id='stripe', kind='system_ext', name='Stripe',
              desc='Hosted Checkout, subscriptions and card payments. Card data never reaches RepRise.')
MAIL = dict(id='mail', kind='system_ext', name='Email delivery provider',
            desc='Delivers account, subscription and coaching emails. Provider not chosen yet.')

L1 = dict(
    title='RepRise — System Context',
    subtitle='C4 Level 1 · System Context diagram for RepRise: who uses it, why, and what it connects to',
    nodes=[dict(USER), dict(TRAINER), dict(ADMIN),
           dict(id='reprise', kind='system', name='RepRise', w=300,
                desc='Fitness memberships with trainer coaching: trainer matching, calendar sessions, programs, progress tracking, '
                     'check-ins and nutrition plans, sold as Base and Premium subscriptions.'),
           dict(STRIPE), dict(MAIL)],
    ranks=[['user', 'trainer', 'admin'], ['stripe', 'mail']],
    order=[['user', 'trainer', 'admin']],
    edges=[
        dict(src='user', dst='reprise', label='Buys a membership and picks a trainer; follows programs, logs workouts, books sessions; '
                                              'Premium: check-ins and a nutrition plan', lw=210),
        dict(src='trainer', dst='reprise', label='Sets profile, client limit and availability; publishes programs, runs sessions; '
                                                 'for Premium clients answers check-ins and writes nutrition plans', lw=210),
        dict(src='admin', dst='reprise', label='Approves trainers, manages plans, reassigns trainers when asked, pays trainers '
                                               'from a monthly report, handles support, reviews audit records', lw=210),
        dict(src='reprise', dst='stripe', label='Creates Checkout sessions and manages subscriptions', tech='HTTPS'),
        dict(src='stripe', dst='reprise', label='Sends signed payment, subscription and Checkout-expired events', tech='Webhook, HTTPS', flip=True),
        dict(src='user', dst='stripe', label='Pays on the hosted Checkout page', tech='HTTPS', minlen=2),
        dict(src='reprise', dst='mail', label='Asks for account, subscription and coaching emails', tech='HTTPS'),
        dict(src='mail', dst='user', label='Emails notices to', flip=True, minlen=2),
    ],
    table=dict(title='What each membership level gives', cols=['', 'Base', 'Premium'], widths=[150, 0.5, 0.5], rows=[
        ['Member', 'Their own trainer, picked from trainers with room; trainer-written programs for their experience and equipment; '
                   'a workout log and progress history; 25-minute sessions with their trainer, booked on a calendar.',
                   'Everything in Base, plus 45-minute sessions, written check-ins with their trainer and a trainer-written nutrition plan.'],
        ['Trainer', 'A fixed monthly payment for each active Base client.', 'A higher fixed monthly payment for each active Premium client.'],
    ]),
    notes=['A member picks a trainer who has room before paying. RepRise holds that spot until Stripe confirms the payment, or releases it '
           'if Checkout expires. Sessions take place by video link or in person; RepRise handles the booking.',
           'Everything on this diagram is in scope. Stripe and the email provider are third-party services: RepRise builds the '
           'integration with them, not the services themselves.'],
)


L2 = dict(
    title='RepRise — Containers',
    subtitle='C4 Level 2 · Container diagram for RepRise: the apps and data store inside the system, and who talks to them',
    nodes=[dict(USER), dict(TRAINER), dict(ADMIN),
           dict(id='web', kind='web', name='Web application', tech='React, TypeScript',
                desc='Role-specific screens: membership, trainer choice, session booking, programs, nutrition plans, progress and '
                     'check-ins for users; profile, availability and client work for trainers; administration.'),
           dict(id='api', kind='container', name='Backend API', tech='ASP.NET Core, C#', w=270,
                desc='One process (modular monolith): Auth, Account, Financial, Coaching, Email and Audit Log. '
                     'Also receives Stripe webhooks.'),
           dict(id='db', kind='db', name='Application database', tech='SQL Server / Azure SQL',
                desc='EF Core. Each module owns its records: users and sessions, memberships, payments, trainer profiles, '
                     'bookings and coaching, emails, audit events.'),
           dict(STRIPE), dict(MAIL)],
    clusters=[dict(id='reprise', name='RepRise', type='[Software System]', nodes=['web', 'api', 'db'])],
    ranks=[['user', 'trainer', 'admin']],
    order=[['user', 'trainer', 'admin']],
    edges=[
        dict(src='user', dst='web', label='Chooses a membership and a trainer, books sessions, follows programs and nutrition plans, '
                                          'logs workouts, submits check-ins', tech='HTTPS', lw=190),
        dict(src='trainer', dst='web', label='Sets profile and availability, runs sessions, publishes programs, writes nutrition plans, '
                                             'replies to check-ins', tech='HTTPS', lw=190),
        dict(src='admin', dst='web', label='Approves trainers, manages plans, reassigns trainers, reviews the trainer pay report '
                                           'and audit records', tech='HTTPS', lw=190),
        dict(src='web', dst='api', label='Makes API calls', tech='JSON/HTTPS, same-origin session cookie + CSRF token', lw=210),
        dict(src='api', dst='db', label='Reads and writes module records', tech='EF Core, SQL'),
        dict(src='api', dst='stripe', label='Creates Checkout sessions, manages subscriptions', tech='HTTPS'),
        dict(src='stripe', dst='api', label='Sends signed webhooks: payments, subscriptions, expired Checkout', tech='HTTPS', flip=True, lw=170),
        dict(src='user', dst='stripe', label='Pays on hosted Checkout (redirect from the web app)', tech='HTTPS', minlen=3),
        dict(src='api', dst='mail', label='Sends emails', tech='HTTPS'),
        dict(src='mail', dst='user', label='Emails notices to', flip=True, minlen=2),
    ],
    legend_extra=['boundary:System boundary'],
    notes=['The React files may be served by the API, but the browser app and the server are still separate containers. '
           'There is no separate webhook function or microservice: Stripe webhooks arrive at the Backend API.',
           'Sessions take place by video link or in person; RepRise stores the booking and the trainer’s meeting details.'],
)
