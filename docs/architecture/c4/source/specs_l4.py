"""RepRise C4 Level 4: one code diagram per component."""
from specs_l12 import USER, TRAINER, ADMIN, STRIPE, MAIL
from specs_l3 import C

DB = dict(id='db', kind='db', name='Application database', tech='SQL Server / Azure SQL', desc='EF Core', w=210)


def cls(id, stereo, name, members=(), **kw):
    return dict(id=id, kind='class', stereo=stereo, name=name, members=list(members), **kw)


def comp(cid, **kw):
    n = dict(C[cid]); n.pop('tag', None); n.pop('proposed', None); n['w'] = 200
    n['desc'] = kw.pop('desc', '')
    n.update(kw)
    return n


AUDIT = cls('audit_w', 'contract', 'IAuditWriter (Audit Log)', ['RecordAsync(auditEvent)'], w=230)
AE = lambda src: dict(src=src, dst='audit_w', label='Audit event', style='audit')
CALL = lambda s, d, l, **k: dict(src=s, dst=d, label=l, **k)


def view(cid, title, nodes, inside, edges, notes, sub=None, ranks=(), order=(), persons=(), part=None):
    clusters = [dict(id='comp', name=f'{title}', type='[Component: C#]', nodes=inside, fill='#F4F8FC',
                     subclusters=sub or [])]
    sfx = f' — {part}' if part else ''
    return dict(title=f'RepRise — {title} code design{sfx}',
                subtitle=f'C4 Level 4 · Code diagram for the {title} component{sfx}: the classes behind each thing a person does',
                nodes=nodes, clusters=clusters, edges=edges, ranks=list(ranks), order=list(order),
                notes=notes, legend_extra=['boundary:Component boundary'],
                graph=dict(nodesep=0.45, ranksep=0.75))


# ------------------------------------------------------------------ Auth
AUTH = view('auth', 'Auth', [
    dict(USER), dict(TRAINER), dict(ADMIN),
    cls('ctl', 'controller', 'AuthController', ['SignUp(request)', 'SignIn(request)', 'SignOut()', 'ChangePassword(request)']),
    cls('pipe', 'framework', 'ASP.NET Core authorization', ['[Authorize] on every protected endpoint (Account, Coaching, Audit Log)'], w=270),
    cls('reg', 'service', 'RegistrationService', ['SignUpAsync(request)', '  creates the account with the User role']),
    cls('signin', 'service', 'SignInService', ['SignInAsync(credentials)', '  anti-forgery + rate limit; generic failure; lockout',
                                               'SignOutAsync()', '  revokes the session, then clears the cookie']),
    cls('pwd', 'service', 'PasswordService', ['ChangePasswordAsync(userId, request)']),
    cls('authz', 'handler', 'SessionAuthorizationHandler', ['session current and not revoked', 'user enabled, role matches',
                                                            '401 not signed in · 403 wrong role'], w=280),
    cls('um', 'framework', 'UserManager<AppUser>', ['ASP.NET Core Identity:', 'password hashing, lockout']),
    cls('store', 'interface', 'ISessionStore', ['SaveAsync(ticket)', 'FindAsync(ticketHash)', 'RevokeAsync(ticketId)']),
    cls('user_e', 'entity', 'AppUser', ['Id', 'Email', 'Role: User | Trainer | Administrator', 'IsEnabled']),
    cls('ticket', 'entity', 'SessionTicket', ['UserId', 'TicketHash', 'ExpiresAt', 'RevokedAt?']),
    dict(AUDIT), dict(DB)],
    ['ctl', 'reg', 'signin', 'pwd', 'authz', 'um', 'store', 'user_e', 'ticket'],
    [CALL('user', 'ctl', 'Signs up, signs in and out, changes password', tech='web app → JSON/HTTPS', lw=170),
     CALL('trainer', 'ctl', 'Signs in', tech='web app → JSON/HTTPS'),
     CALL('admin', 'ctl', 'Signs in', tech='web app → JSON/HTTPS'),
     CALL('ctl', 'reg', 'SignUp'), CALL('ctl', 'signin', 'SignIn, SignOut'), CALL('ctl', 'pwd', 'ChangePassword'),
     CALL('pipe', 'authz', 'Runs for each protected request'),
     CALL('reg', 'um', 'Creates the user'), CALL('signin', 'um', 'Checks password and lockout'), CALL('pwd', 'um', 'Changes the password'),
     CALL('signin', 'store', 'Saves the ticket hash before issuing the cookie; revokes on sign-out', lw=170),
     CALL('authz', 'store', 'Looks up the session'),
     CALL('um', 'user_e', 'Stores'), CALL('store', 'ticket', 'Stores'),
     CALL('store', 'db', 'Sessions', tech='EF Core'), CALL('um', 'db', 'Users and roles', tech='EF Core'),
     AE('reg'), AE('pwd')],
    ['To be decided: which class approves trainer accounts, and whether password reset by email is in scope.'],
    ranks=[['user', 'trainer', 'admin', 'pipe']], order=[['user', 'trainer', 'admin', 'pipe']])

# ------------------------------------------------------------------ Account
ACCOUNT = view('account', 'Account', [
    dict(USER), dict(ADMIN), comp('coaching', desc='Checks benefits before coaching actions'), comp('financial', desc='Delivers verified subscription state'),
    cls('mctl', 'controller', 'MembershipController', ['GetPlans()', 'SelectMembership(planId, trainerId)', 'ChangePlan(planId)', 'Cancel()', 'GetStatements()'], w=290),
    cls('pctl', 'controller', 'PlanAdminController', ['CreatePlan(request)', 'UpdatePlan(planId, request)']),
    cls('msvc', 'service', 'MembershipService', ['SelectMembershipAsync(userId, planId, trainerId)', '  1 holds the trainer’s spot in Coaching',
                                                 '  2 starts Checkout; membership stays Pending', 'ChangePlanAsync(userId, planId)', 'CancelAsync(userId)',
                                                 'GetStatementsAsync(userId)'], w=320),
    cls('psvc', 'service', 'PlanService', ['CreatePlanAsync(request)', 'UpdatePlanAsync(planId, request)']),
    cls('prov', 'service', 'ProvisioningService', ['ApplyVerifiedSubscriptionAsync(state)', '  activates the membership and trainer spot;',
                                                   '  a retry never grants access twice', 'CheckoutExpiredAsync(requestId)', '  releases the held spot'], w=310),
    cls('ent', 'service', 'EntitlementService', ['GetBenefitsAsync(userId)']),
    cls('isync', 'interface', 'ISubscriptionSync', ['ApplyVerifiedSubscriptionAsync(state)', 'CheckoutExpiredAsync(requestId)'], w=280),
    cls('ient', 'interface', 'IEntitlementReader', ['GetBenefitsAsync(userId)']),
    cls('plan', 'entity', 'MembershipPlan', ['Id, Name, Price', 'SessionMinutes: 25 | 45', 'IncludesCheckIns', 'IncludesNutritionPlan',
                                             'monthly allowance limits']),
    cls('mem', 'entity', 'Membership', ['UserId, PlanId, RequestId', 'Status: Pending → Active']),
    cls('repo', 'interface', 'IAccountRepository', ['plans, memberships']),
    cls('gw', 'contract', 'IFinancialGateway (Financial)', ['StartCheckoutAsync(userId, planId, requestId)', 'ChangeSubscriptionAsync(userId, planId)'], w=300),
    cls('ita', 'contract', 'ITrainerAssignments (Coaching)', ['HoldSpotAsync(userId, trainerId, requestId)', 'ActivateAsync(requestId)',
                                                               'ReleaseAsync(requestId)'], w=290),
    dict(AUDIT), dict(DB)],
    ['mctl', 'pctl', 'msvc', 'psvc', 'prov', 'ent', 'isync', 'ient', 'plan', 'mem', 'repo'],
    [CALL('user', 'mctl', 'Chooses a membership and a trainer, changes plan, cancels, views statements', tech='web app → JSON/HTTPS', lw=170),
     CALL('admin', 'pctl', 'Manages plans and their benefits', tech='web app → JSON/HTTPS'),
     CALL('mctl', 'msvc', 'Calls'), CALL('pctl', 'psvc', 'Calls'),
     CALL('msvc', 'ita', 'Holds the trainer’s spot', minlen=2), CALL('msvc', 'gw', 'Starts Checkout with the server-selected plan', lw=160, minlen=2),
     CALL('prov', 'ita', 'Activates or releases the spot', minlen=2),
     CALL('financial', 'isync', 'Verified state, expired Checkout'), CALL('prov', 'isync', 'implements', flip=True),
     CALL('coaching', 'ient', 'Checks benefits'), CALL('ent', 'ient', 'implements', flip=True),
     CALL('msvc', 'mem', 'Creates (Pending), changes, cancels'), CALL('prov', 'mem', 'Activates; updates benefits'),
     CALL('psvc', 'plan', 'Creates, updates'), CALL('ent', 'plan', 'Reads benefits'),
     CALL('msvc', 'repo', 'Loads, saves'), CALL('psvc', 'repo', 'Loads, saves'), CALL('prov', 'repo', 'Loads, saves'), CALL('ent', 'repo', 'Reads'),
     CALL('repo', 'db', 'Account records', tech='EF Core'),
     dict(AE('msvc'), minlen=2), dict(AE('psvc'), minlen=2), dict(AE('prov'), minlen=2)],
    ['Plan benefits are data: changing what Base or Premium includes means editing a plan, not changing code.',
     'To be decided: where statement and payment-history data comes from (Account or Financial), membership statuses beyond Pending and Active, '
     'overdue-payment and cancellation rules, and the process for administrator billing corrections.'])

# ------------------------------------------------------------------ Financial
FINANCIAL = view('financial', 'Financial', [
    dict(USER), comp('account', desc='Starts Checkout; receives verified state'), dict(STRIPE, w=230),
    cls('igw', 'interface', 'IFinancialGateway', ['StartCheckoutAsync(userId, planId, requestId)', 'ChangeSubscriptionAsync(userId, planId)'], w=300),
    cls('chk', 'service', 'CheckoutService', ['price comes from the server-selected plan', 'requestId = Stripe idempotency key',
                                              'no database transaction held during the Stripe call'], w=300),
    cls('wctl', 'controller', 'StripeWebhookController', ['Receive()', '  reads the raw body and Stripe-Signature header']),
    cls('wproc', 'service', 'WebhookProcessor', ['ProcessAsync(rawBody, signature)', '1 verify the signature on the raw body',
                                                 '2 skip events already handled', '3 get current session + payment evidence',
                                                 '4 check account, amount, currency', '5 save receipt + state in one transaction',
                                                 '6 acknowledge only after commit',
                                                 'Checkout expired → tell Account to release the spot'], w=320),
    cls('stc', 'interface', 'IStripeClient', ['CreateCheckoutSessionAsync(...)', 'GetSessionAsync(sessionId)', 'UpdateSubscriptionAsync(...)']),
    cls('creq', 'entity', 'CheckoutRequest', ['RequestId (stable)', 'UserId, PlanId', 'StripeSessionId', 'Status']),
    cls('rcpt', 'entity', 'StripeEventReceipt', ['EventId (unique)', 'Outcome: Processed | Ignored | Investigate']),
    cls('sub', 'entity', 'SubscriptionRecord', ['UserId', 'StripeSubscriptionId', 'VerifiedStatus']),
    cls('repo', 'interface', 'IFinancialRepository', ['checkout requests, receipts, subscriptions']),
    cls('sync', 'contract', 'ISubscriptionSync (Account)', ['ApplyVerifiedSubscriptionAsync(state)', 'CheckoutExpiredAsync(requestId)'], w=280),
    cls('notify', 'contract', 'INotificationRequester (Email)', ['RequestAsync(notice)'], w=260),
    dict(AUDIT), dict(DB)],
    ['igw', 'chk', 'wctl', 'wproc', 'stc', 'creq', 'rcpt', 'sub', 'repo'],
    [CALL('account', 'igw', 'Starts Checkout / plan change'), CALL('chk', 'igw', 'implements', flip=True),
     CALL('chk', 'stc', 'Creates the Checkout session'), CALL('chk', 'creq', 'Saves before calling Stripe'),
     CALL('user', 'stripe', 'Pays on the hosted Checkout page', tech='HTTPS', lw=150),
     CALL('stripe', 'wctl', 'Sends signed payment, subscription and Checkout-expired events', tech='Webhook, HTTPS', lw=170),
     CALL('wctl', 'wproc', 'Raw body + signature'),
     CALL('wproc', 'stc', 'Gets payment evidence'),
     CALL('stc', 'stripe', 'Stripe API', tech='HTTPS', constraint=False),
     CALL('wproc', 'rcpt', 'Records'), CALL('wproc', 'sub', 'Updates verified state'),
     CALL('chk', 'repo', 'Saves'), CALL('wproc', 'repo', 'One transaction'),
     CALL('repo', 'db', 'Financial records', tech='EF Core'),
     CALL('wproc', 'sync', 'Verified state; expired Checkout', minlen=2), CALL('wproc', 'notify', 'Subscription notices', minlen=2),
     dict(AE('chk'), minlen=2), dict(AE('wproc'), minlen=2)],
    ['To be decided: whether Account’s provisioning runs inside the webhook’s transaction or after it, and the full list of Stripe event types handled.'],
    ranks=[['user', 'account']])

# ------------------------------------------------------------------ Coaching (three views)
CONTRACTS = lambda: [cls('ient', 'contract', 'IEntitlementReader (Account)', ['GetBenefitsAsync(userId)'], w=250),
                     cls('notify', 'contract', 'INotificationRequester (Email)', ['RequestAsync(notice)'], w=260),
                     dict(AUDIT), dict(DB)]
REPO = lambda: cls('repo', 'interface', 'ICoachingRepository', ['loads and saves coaching records'], w=250)
ASSIGN_E = lambda: cls('ta', 'entity', 'TrainerAssignment', ['UserId, TrainerId, RequestId', 'Status: Held | Active | Ended'], w=240)

COACH_MATCH = view('coaching', 'Coaching', [
    dict(USER), dict(TRAINER), dict(ADMIN), comp('account', desc='Holds, activates, releases spots'),
    cls('tctl', 'controller', 'TrainersController', ['ListTrainersWithRoom()', 'GetProfile(trainerId)', 'UpdateMyProfile(request)',
                                                     'SetAvailability(weeklySlots)'], w=260),
    cls('actl', 'controller', 'AssignmentsController', ['GetMyClients()', 'Reassign(userId, trainerId)', 'GetPayReport(month)'], w=250),
    cls('sctl', 'controller', 'SessionsController', ['GetOpenSlots(trainerId)', 'Book(slot)', 'Cancel(sessionId)', 'SetMeetingDetails(sessionId, details)'], w=280),
    cls('tps', 'service', 'TrainerProfileService', ['lists approved trainers below their client limit', 'UpdateProfileAsync, SetAvailabilityAsync'], w=290),
    cls('asv', 'service', 'AssignmentService', ['HoldSpotAsync / ActivateAsync / ReleaseAsync', '  only while the trainer has room',
                                               'ReassignAsync(userId, trainerId)', 'GetPayReportAsync(month)', '  active clients per trainer and level'], w=300),
    cls('ssv', 'service', 'SessionService', ['BookAsync(actor, slot)', '  slot inside availability and free', '  length from plan: 25 or 45 min',
                                            '  uses one session allowance', 'CancelAsync(actor, sessionId)'], w=270),
    cls('ita', 'interface', 'ITrainerAssignments', ['HoldSpotAsync(userId, trainerId, requestId)', 'ActivateAsync(requestId)', 'ReleaseAsync(requestId)'], w=290),
    cls('tp', 'entity', 'TrainerProfile', ['TrainerId', 'Specialties, Approach', 'ClientLimit, IsAcceptingClients'], w=240),
    cls('av', 'entity', 'TrainerAvailability', ['TrainerId', 'DayOfWeek, StartTime, EndTime', 'TimeZone'], w=240),
    ASSIGN_E(),
    cls('ses', 'entity', 'Session', ['UserId, TrainerId', 'StartsAt (UTC), DurationMinutes', 'MeetingDetails (link or place)', 'Status: Booked | Cancelled'], w=260),
    cls('ua', 'entity', 'UsageAllowance', ['UserId, Kind (session | check-in)', 'Period, Limit, Used', 'TryReserve(operationId)'], w=250),
    REPO()] + CONTRACTS(),
    ['ita', 'repo'],
    [CALL('user', 'tctl', 'Picks a trainer with room', tech='web app → JSON/HTTPS'),
     CALL('user', 'sctl', 'Books and cancels sessions', tech='web app → JSON/HTTPS'),
     CALL('trainer', 'tctl', 'Sets profile, client limit and availability', lw=150),
     CALL('trainer', 'sctl', 'Adds the video link or place'),
     CALL('trainer', 'actl', 'Sees their clients'),
     CALL('admin', 'actl', 'Reassigns trainers; pulls the monthly pay report', lw=160),
     CALL('account', 'ita', 'Holds, activates, releases the spot', lw=150),
     CALL('asv', 'ita', 'implements', flip=True),
     CALL('tctl', 'tps', 'Calls'), CALL('actl', 'asv', 'Calls'), CALL('sctl', 'ssv', 'Calls'),
     CALL('tps', 'tp', 'Reads, updates'), CALL('tps', 'av', 'Sets'),
     CALL('asv', 'ta', 'Holds, activates, ends'), CALL('asv', 'tp', 'Checks room'),
     CALL('ssv', 'av', 'Checks the slot'), CALL('ssv', 'ses', 'Creates, cancels'), CALL('ssv', 'ua', 'Uses one session'),
     CALL('ssv', 'ta', 'Member must be the trainer’s client', lw=140),
     CALL('ssv', 'ient', 'Session length and allowance', minlen=2), CALL('asv', 'ient', 'Client’s level for the pay report', minlen=2, lw=150),
     CALL('ssv', 'notify', 'Booking notices', minlen=2),
     CALL('tps', 'repo', 'Loads, saves'), CALL('asv', 'repo', 'Loads, saves'), CALL('ssv', 'repo', 'Loads, saves'),
     CALL('repo', 'db', 'Coaching records', tech='EF Core'),
     dict(AE('asv'), minlen=2), dict(AE('ssv'), minlen=2)],
    ['A trainer appears in the list only while approved and below their client limit. Trainers choose clients by setting that limit; '
     'there is no accept or decline step. Members switch trainers through support, and an administrator reassigns them.',
     'Trainers are paid outside RepRise from the monthly pay report: a fixed amount per active Base client and a higher one per Premium client.',
     'To be decided: sessions per month, cancellation and no-show rules, and how an approved trainer gets onto the list.'],
    sub=[dict(id='m1', name='Trainer profiles', type='', nodes=['tctl', 'tps', 'tp', 'av'], fill='#FFFFFF'),
         dict(id='m2', name='Matching and pay report', type='', nodes=['actl', 'asv', 'ta'], fill='#FFFFFF'),
         dict(id='m3', name='Calendar sessions', type='', nodes=['sctl', 'ssv', 'ses', 'ua'], fill='#FFFFFF')],
    ranks=[['user', 'trainer', 'admin', 'account']], order=[['user', 'trainer', 'admin', 'account']],
    part='trainer matching and sessions')

COACH_PROG = view('coaching', 'Coaching', [
    dict(USER), dict(TRAINER),
    cls('pc', 'controller', 'ProgramsController', ['GetMyProgram()', 'PublishProgram(request)', 'AdaptForClient(clientId, request)'], w=270),
    cls('nc', 'controller', 'NutritionPlansController', ['GetMyPlan()', 'SavePlan(clientId, request)'], w=250),
    cls('gc', 'controller', 'ProgressController', ['LogCompletion(request)', 'GetHistory()'], w=230),
    cls('ps', 'service', 'ProgramService', ['PublishAsync(actor, request)', 'AdaptAsync(actor, clientId, request)', 'GetForUserAsync(actor)'], w=270),
    cls('ns', 'service', 'NutritionPlanService', ['SaveAsync(actor, clientId, request)', '  Premium client of this trainer only', 'GetForUserAsync(actor)'], w=280),
    cls('gs', 'service', 'ProgressService', ['LogCompletionAsync(actor, request)', 'GetHistoryAsync(actor)'], w=250),
    cls('prog', 'entity', 'Program', ['Id, TrainerId', 'ExperienceLevel, Equipment', 'Version'], w=220),
    cls('np', 'entity', 'NutritionPlan', ['Id, UserId, TrainerId', 'Version, Content', '(a written plan; no food tracking)'], w=250),
    cls('wc', 'entity', 'WorkoutCompletion', ['UserId, ProgramId', 'CompletedAt'], w=210),
    ASSIGN_E(), REPO(),
    cls('ient', 'contract', 'IEntitlementReader (Account)', ['GetBenefitsAsync(userId)'], w=250),
    dict(AUDIT), dict(DB)],
    ['pc', 'nc', 'gc', 'ps', 'ns', 'gs', 'prog', 'np', 'wc', 'ta', 'repo'],
    [CALL('user', 'pc', 'Views their program', tech='web app → JSON/HTTPS'),
     CALL('user', 'nc', 'Reads their nutrition plan (Premium)', lw=140),
     CALL('user', 'gc', 'Logs workouts, views history'),
     CALL('trainer', 'pc', 'Publishes and adapts programs', tech='web app → JSON/HTTPS'),
     CALL('trainer', 'nc', 'Writes nutrition plans for Premium clients', lw=150),
     CALL('pc', 'ps', 'Calls'), CALL('nc', 'ns', 'Calls'), CALL('gc', 'gs', 'Calls'),
     CALL('ps', 'prog', 'Publishes versions'), CALL('ns', 'np', 'Saves a new version'), CALL('gs', 'wc', 'Records'),
     CALL('ns', 'ta', 'Checks the trainer is assigned'), CALL('ps', 'ta', 'Checks the trainer is assigned'),
     CALL('ns', 'ient', 'Checks Premium', minlen=2), CALL('ps', 'ient', 'Checks active membership', minlen=2),
     CALL('ps', 'repo', 'Loads, saves'), CALL('ns', 'repo', 'Loads, saves'), CALL('gs', 'repo', 'Loads, saves'),
     CALL('repo', 'db', 'Coaching records', tech='EF Core'),
     dict(AE('ps'), minlen=2), dict(AE('ns'), minlen=2)],
    ['Every member gets trainer-written programs and progress history. Only Premium members get a nutrition plan, written by their own trainer.'],
    ranks=[['user', 'trainer']], order=[['user', 'trainer']],
    part='programs, nutrition plans and progress')

COACH_CHECK = view('coaching', 'Coaching', [
    dict(USER), dict(TRAINER),
    cls('cc', 'controller', 'CheckInsController', ['Submit(request)', 'Reply(checkInId, request)', 'GetReviewsDue()'], w=250),
    cls('cs', 'service', 'CheckInService', ['SubmitCheckInAsync(actor, request)', 'ReplyToCheckInAsync(actor, request)', 'GetReviewsDueAsync(actor)'], w=270),
    cls('ci', 'entity', 'CheckIn', ['Id, UserId, TrainerId, Status', 'Submit(); AddTrainerReply()'], w=230),
    cls('ua', 'entity', 'UsageAllowance', ['UserId, Kind (session | check-in)', 'Period, Limit, Used', 'TryReserve(operationId)', '  never uses an allowance twice'], w=250),
    cls('actor', 'value object', 'ActorContext', ['UserId, Role', 'from the authenticated request'], w=220),
    ASSIGN_E(),
    cls('repo', 'interface', 'ICoachingRepository', ['CommitCheckInAndAudit(...)', '  check-in, allowance and audit entry', '  saved together'], w=270)] + CONTRACTS(),
    ['cc', 'cs', 'ci', 'ua', 'actor', 'ta', 'repo'],
    [CALL('user', 'cc', 'Submits check-ins (Premium)', tech='web app → JSON/HTTPS'),
     CALL('trainer', 'cc', 'Sees reviews due, replies', tech='web app → JSON/HTTPS'),
     CALL('cc', 'cs', 'Calls'),
     CALL('cs', 'actor', 'Uses the caller'), CALL('cs', 'ta', 'Checks the assigned trainer'),
     CALL('cs', 'ci', 'Creates or updates'), CALL('cs', 'ua', 'Reserves one check-in'),
     CALL('cs', 'ient', 'Checks Premium', minlen=2), CALL('cs', 'notify', 'Check-in notices', minlen=2),
     CALL('cs', 'repo', 'Commits atomically'), CALL('repo', 'db', 'Coaching records', tech='EF Core'),
     dict(AE('repo'), minlen=1)],
    ['Check-ins need active Premium benefits; trainer replies need a current assignment. A retry reuses the operation id, so an allowance is never used twice.',
     'To be decided: check-ins per month and the trainer’s response window.'],
    ranks=[['user', 'trainer']], order=[['user', 'trainer']],
    part='check-ins')

# ------------------------------------------------------------------ Email
EMAIL = view('email', 'Email', [
    comp('financial', desc='Subscription notices'), comp('coaching', desc='Booking and check-in notices'), dict(USER), dict(MAIL, w=230),
    cls('inr', 'interface', 'INotificationRequester', ['RequestAsync(notice)']),
    cls('ns', 'service', 'NotificationService', ['saves a DeliveryRequest,', 'sends it, records the outcome']),
    cls('dr', 'entity', 'DeliveryRequest', ['Id', 'Recipient', 'Kind: Account | Subscription | Coaching', 'Status']),
    cls('ies', 'interface', 'IEmailSender', ['SendAsync(message)']),
    cls('pcl', 'service', 'EmailProviderClient', ['implements IEmailSender for the', 'chosen provider (not chosen yet)']),
    cls('repo', 'interface', 'IEmailRepository', ['delivery requests']),
    dict(AUDIT), dict(DB)],
    ['inr', 'ns', 'dr', 'ies', 'pcl', 'repo'],
    [CALL('financial', 'inr', 'Subscription notices'), CALL('coaching', 'inr', 'Coaching notices: bookings, check-ins'),
     CALL('ns', 'inr', 'implements', flip=True),
     CALL('ns', 'dr', 'Creates, updates status'), CALL('ns', 'ies', 'Sends'), CALL('pcl', 'ies', 'implements', flip=True),
     CALL('pcl', 'mail', 'Provider API', tech='HTTPS'),
     CALL('mail', 'user', 'Delivers emails to', flip=True),
     CALL('ns', 'repo', 'Saves'), CALL('repo', 'db', 'Delivery requests', tech='EF Core'),
     AE('ns')],
    ['No person calls Email directly. To be decided: which component sends account notices (sign-up, password), the provider, and retry rules for failed delivery.'],
    ranks=[['financial', 'coaching']])

# ------------------------------------------------------------------ Audit Log
AUDITV = view('audit', 'Audit Log', [
    dict(ADMIN), comp('auth'), comp('account'), comp('financial'), comp('coaching'), comp('email'),
    cls('iaw', 'interface', 'IAuditWriter', ['RecordAsync(auditEvent)']),
    cls('svc', 'service', 'AuditService', ['RecordAsync(auditEvent)', 'SearchAsync(filter)']),
    cls('ctl', 'controller', 'AuditController', ['Search(filter)', '  administrators only']),
    cls('ev', 'entity', 'AuditEvent', ['Id', 'ActorUserId, ActorRole', 'Action: Create | Update | Delete', 'EntityType, EntityId', 'OccurredAt']),
    cls('repo', 'interface', 'IAuditRepository', ['AddAsync(auditEvent)', 'SearchAsync(filter)']),
    dict(DB)],
    ['iaw', 'svc', 'ctl', 'ev', 'repo'],
    [dict(src=c, dst='iaw', label='Create, update, delete events', style='audit') for c in ('auth', 'account', 'financial', 'coaching', 'email')] +
    [CALL('svc', 'iaw', 'implements', flip=True),
     CALL('admin', 'ctl', 'Reviews audit records', tech='web app → JSON/HTTPS'),
     CALL('ctl', 'svc', 'Search'), CALL('svc', 'ev', 'Creates'), CALL('svc', 'repo', 'Adds, searches'),
     CALL('repo', 'db', 'Audit events', tech='EF Core')],
    ['To be decided: the exact fields of an audit record, how long records are kept, and whether they are append-only.'],
    ranks=[['auth', 'account', 'financial', 'coaching', 'email', 'admin']],
    order=[['auth', 'account', 'financial', 'coaching', 'email', 'admin']])

SPECS = [('10-L4-1-auth', AUTH), ('11-L4-2-account', ACCOUNT), ('12-L4-3-financial', FINANCIAL),
         ('13-L4-4a-coaching-matching-sessions', COACH_MATCH), ('13-L4-4b-coaching-programs-nutrition', COACH_PROG),
         ('13-L4-4c-coaching-check-ins', COACH_CHECK), ('14-L4-5-email', EMAIL), ('15-L4-6-audit-log', AUDITV)]
