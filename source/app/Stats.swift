import AppKit
import Foundation

/// Statistiques anonymes de Dormer : combien de Mac l'ont installé, combien l'utilisent chaque jour,
/// et si tout marche bien après le premier jour.
///
/// Ce qui part, et rien d'autre :
/// - toujours, une seule fois, pour une installation neuve : `{"event":"install","version":"0.8.1","macos":"15.2"}`.
///   Envoyé quand la page « Ta vie privée » de la bienvenue, qui le dit, est passée ou fermée ; sinon une heure après,
///   au réveil du Mac ou au lancement suivant
/// - ou, une seule fois, à la mise à jour d'un Dormer jamais compté : `{"event":"existing", …}` (mêmes champs)
/// Le reste seulement avec l'accord de la personne :
/// - au premier lancement d'une nouvelle version : `{"event":"update", …}` (mêmes champs)
/// - au plus une fois par jour d'utilisation : `{"event":"active", …}` (mêmes champs)
/// - une seule fois, après 24 h : `{"ok":true|false,"version":"0.8.1"}` si la personne répond
///
/// Aucun identifiant n'est créé ni envoyé : le serveur (diag-worker, /hello et /feedback) ne fait
/// qu'ajouter 1 à des compteurs du jour. On ne peut donc ni reconnaître un Mac ni relier deux jours.
///
/// Branchement dans l'app :
/// ```swift
/// // applicationDidFinishLaunching, en tout premier (avant que l'app n'écrive ses réglages :
/// // c'est ce qui permet de reconnaître une mise à jour depuis une version sans statistiques)
/// Stats.start(reportProblem: { /* ouvrir Réglages › Général › Signaler un problème… */ })
///
/// // Réglages › Général
/// Toggle("Envoyer des statistiques anonymes", isOn: $statsEnabled)   // @AppStorage(Stats.enabledKey)
/// ```
@MainActor
enum Stats {
	static let enabledKey = "stats.enabled"
	private static let installSentKey = "stats.installSent"
	private static let lastVersionKey = "stats.lastVersion"
	private static let lastActiveDayKey = "stats.lastActiveDay"
	private static let firstLaunchKey = "stats.firstLaunch"
	private static let feedbackDoneKey = "stats.feedbackDone"
	private static let firstEventKey = "stats.firstEvent"
	private static let installCountKey = "stats.installCount"

	private static let base = URL(string: "https://diag.dormernotch.com")!
	private static let defaults = UserDefaults.standard
	private static var timer: Timer?
	private static var reportProblem: (() -> Void)?
	private static let startedAt = Date()
	/// Dormer avait déjà des réglages sur ce Mac avant la première version avec statistiques.
	private static var hadDormerBefore = false
	/// Le compteur d'installations attend que la personne ait pu lire qu'il existe : page « Ta vie privée » (Mac neuf)
	/// ou « Quoi de neuf » (mise à jour).
	private static var waitsForWelcome = false
	private static var sendingInstall = false

	/// Désactivé sauf accord via le réglage « Envoyer des statistiques anonymes ».
	static var isEnabled: Bool {
		StatsGate.enabled(defaults.object(forKey: enabledKey))
	}

	/// Build de développement (`dev.sh`, Xcode, sans numéro de version) : rien n'est envoyé, ni installation, ni mise à jour,
	/// ni jour d'utilisation, ni avis. Pour tester l'envoi : variable d'environnement `DORMER_STATS_TEST=1`.
	static let isDevelopmentBuild = StatsGate.isDevelopmentBuild(env: ProcessInfo.processInfo.environment,
	                                                             infoDictionary: Bundle.main.infoDictionary,
	                                                             bundlePath: Bundle.main.bundlePath)

	private static var canSend: Bool { StatsGate.maySend(enabled: isEnabled, development: isDevelopmentBuild, installOnly: false) }

	/// À appeler une fois, au lancement. Dormer reste ouvert des jours entiers : on revérifie
	/// toutes les heures et à chaque réveil du Mac pour compter chaque jour d'utilisation.
	/// À appeler en tout premier (avant que l'app n'écrive ses réglages) : note si Dormer était déjà là.
	static func prepare() {
		guard !defaults.bool(forKey: installSentKey) else { return }
		// Décidé au tout premier lancement puis gardé (clé « stats. », ignorée par hasOtherDormerSettings)
		let others = hasOtherDormerSettings(), noted = defaults.string(forKey: firstEventKey)
		if defaults.string(forKey: installCountKey) == nil,
		   let count = StatsGate.installCount(saved: nil, countedBefore: false, refused: defaults.object(forKey: enabledKey) as? Bool == false,
		                                      firstEvent: noted, hasOtherSettings: others) {
			defaults.set(count.rawValue, forKey: installCountKey)
			waitsForWelcome = true
		}
		let event = StatsGate.firstEvent(saved: noted, hasOtherSettings: others)
		defaults.set(event, forKey: firstEventKey)
		hadDormerBefore = event == "update"
	}

	static func start(reportProblem: @escaping () -> Void) {
		self.reportProblem = reportProblem
		_ = startedAt
		tick()
		DispatchQueue.main.asyncAfter(deadline: .now() + StatsConsent.delay + 1) { MainActor.assumeIsolated { askConsentIfDue() } }
		timer = Timer.scheduledTimer(withTimeInterval: 3600, repeats: true) { _ in
			MainActor.assumeIsolated { waitsForWelcome = false; tick() }
		}
		NSWorkspace.shared.notificationCenter.addObserver(
			forName: NSWorkspace.didWakeNotification, object: nil, queue: .main
		) { _ in MainActor.assumeIsolated { waitsForWelcome = false; tick() } }
	}

	/// La page « Ta vie privée » de la bienvenue vient d'être passée, ou l'assistant fermé.
	static func welcomeRead() {
		guard waitsForWelcome else { return }
		waitsForWelcome = false
		sendInstall()
	}

	/// « Une installation de plus » (ou « un Dormer déjà là ») : sans accord à donner, une seule fois. Hors ligne, réessayé à chaque passage.
	private static func sendInstall() {
		guard !waitsForWelcome, !sendingInstall,
		      let event = defaults.string(forKey: installCountKey).flatMap(StatsGate.InstallCount.init)?.event else { return }
		sendingInstall = true
		post("/hello", helloBody(event), installOnly: true) { ok in
			sendingInstall = false
			if ok { defaults.set(StatsGate.InstallCount.sent.rawValue, forKey: installCountKey) }
		}
	}

	private static var consentPending: Bool {
		StatsGate.shouldAsk(saved: defaults.object(forKey: enabledKey), countedBefore: defaults.bool(forKey: installSentKey),
		                    asked: defaults.bool(forKey: StatsConsent.askedKey))
	}

	/// Une seule fois, chez ceux qui étaient comptés avant la 1.2 (voir StatsConsent).
	private static func askConsentIfDue() {
		guard !isDevelopmentBuild, consentPending, Date().timeIntervalSince(startedAt) >= StatsConsent.delay else { return }
		// « Tout marche bien ? » attend le lendemain : une carte à la fois
		if !defaults.bool(forKey: feedbackDoneKey) { defaults.set(Date(), forKey: firstLaunchKey) }
		StatsConsent.ask { yes in
			guard yes else { return }
			defaults.set(true, forKey: enabledKey)
			tick(feedback: false)  // pas une deuxième carte dans la foulée
		}
	}

	private static func tick(feedback: Bool = true) {
		askConsentIfDue()
		guard !isDevelopmentBuild else { return }
		// Date gardée sur ce Mac seulement : « Tout marche bien ? » se pose aussi sans statistiques
		if defaults.object(forKey: firstLaunchKey) == nil {
			defaults.set(Date(), forKey: firstLaunchKey)
		}
		sendInstall()
		sendCounts()
		if feedback { askFeedbackIfDue() }
	}

	private static func sendCounts() {
		guard canSend else { return }
		let version = appVersion
		let last = defaults.string(forKey: lastVersionKey)
		if !defaults.bool(forKey: installSentKey), defaults.string(forKey: installCountKey) != nil {
			// Installation déjà comptée à part (sendInstall) : on note seulement d'où partent les mises à jour
			defaults.set(true, forKey: installSentKey)
			defaults.set(version, forKey: lastVersionKey)
		} else if !defaults.bool(forKey: installSentKey) {
			// Première fois avec les statistiques : vraie installation, ou mise à jour depuis
			// une ancienne version de Dormer (ses réglages sont déjà là) ?
			let event = hadDormerBefore ? "update" : "install"
			hello(event) { ok in
				guard ok else { return }
				defaults.set(true, forKey: installSentKey)
				defaults.set(version, forKey: lastVersionKey)
			}
		} else if last != version {
			// Nouvelle version lancée pour la première fois (ou version pas encore notée)
			if last == nil {
				defaults.set(version, forKey: lastVersionKey)
			} else {
				hello("update") { ok in if ok { defaults.set(version, forKey: lastVersionKey) } }
			}
		}
		let today = utcDay()
		if defaults.string(forKey: lastActiveDayKey) != today {
			hello("active") { ok in if ok { defaults.set(today, forKey: lastActiveDayKey) } }
		}
	}

	// MARK: - « Tout marche bien ? »

	/// Une seule fois, au moins 24 h après le premier lancement. Si l'app a déjà sa propre bulle
	/// dans l'encoche, remplace l'alerte par celle-ci et appelle `sendFeedback(ok:)`.
	private static func askFeedbackIfDue() {
		guard StatsGate.shouldAskFeedback(done: defaults.bool(forKey: feedbackDoneKey), first: defaults.object(forKey: firstLaunchKey) as? Date,
		                                  consentPending: consentPending, now: Date())
		else { return }
		defaults.set(true, forKey: feedbackDoneKey)  // on ne redemande jamais, même sans réponse

		let fr = Locale.preferredLanguages.first?.hasPrefix("fr") ?? false
		// Carte non modale sous l'encoche : Échap = « Plus tard »
		let card = DialogRequest(
			key: "feedback",
			title: L10n.pick(french: fr, "Tout marche bien avec Dormer ?", "Is everything working with Dormer?"),
			// Sans accord pour les statistiques, la réponse n'est pas envoyée : pas de phrase sur le compteur
			message: !canSend ? "" : L10n.pick(french: fr, "Ta réponse est anonyme : elle ajoute juste 1 à un compteur 👍 ou 👎.",
				"Your answer is anonymous: it just adds 1 to a 👍 or 👎 counter."),
			choices: [.init(title: L10n.pick(french: fr, "👍 Oui", "👍 Yes")), .init(title: L10n.pick(french: fr, "👎 Pas vraiment", "👎 Not really")),
				.init(title: L10n.pick(french: fr, "Plus tard", "Not now"))],
			cancel: 2,
			// Elle arrive toute seule : elle ne prend pas le clavier de l'app où la personne écrit
			clickOnly: true)
		DialogCenter.shared.ask(card, place: .notch) { reply in
			switch reply.choice {
			case 0:
				sendFeedback(ok: true)
				ReviewInvite.ask()
			case 1:
				sendFeedback(ok: false)
				// La même invitation qu'après 👍 (règle de Trustpilot, voir ReviewInvite), puis le signalement
				ReviewInvite.ask { reportProblem?() }
			default: break
			}
		}
	}

	static func sendFeedback(ok: Bool) {
		guard canSend else { return }
		post("/feedback", ["ok": ok, "version": appVersion]) { _ in }
	}

	// MARK: - Envoi

	private static func hello(_ event: String, done: @escaping @MainActor (Bool) -> Void) {
		post("/hello", helloBody(event), done: done)
	}

	private static func helloBody(_ event: String) -> [String: Any] {
		["event": event, "version": appVersion, "macos": macOSVersion]
	}

	private static func post(_ path: String, _ body: [String: Any], installOnly: Bool = false, done: @escaping @MainActor (Bool) -> Void) {
		// Deuxième garde : aucun envoi ne part d'un build de développement, même par un nouvel appel
		guard StatsGate.maySend(enabled: isEnabled, development: isDevelopmentBuild, installOnly: installOnly) else { return done(false) }
		var req = URLRequest(url: base.appendingPathComponent(path))
		req.httpMethod = "POST"
		req.timeoutInterval = 15
		req.setValue("application/json", forHTTPHeaderField: "Content-Type")
		req.setValue("Dormer/\(appVersion)", forHTTPHeaderField: "User-Agent")
		req.httpBody = try? JSONSerialization.data(withJSONObject: body)
		// Session éphémère : ni cookie ni cache, rien qui pourrait servir à reconnaître le Mac
		PrivateNetwork.direct.dataTask(with: req) { _, res, _ in
			let ok = (res as? HTTPURLResponse)?.statusCode == 204
			IncidentTrace.record(.usageStats, ok ? .ok : .failed)
			DispatchQueue.main.async { MainActor.assumeIsolated { done(ok) } }
		}.resume()
	}

	private static var appVersion: String {
		Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "0"
	}

	private static var macOSVersion: String {
		let v = ProcessInfo.processInfo.operatingSystemVersion
		return v.patchVersion > 0
			? "\(v.majorVersion).\(v.minorVersion).\(v.patchVersion)" : "\(v.majorVersion).\(v.minorVersion)"
	}

	/// Des réglages de Dormer existaient-ils avant les statistiques ? On ne regarde que les noms
	/// des clés, jamais leur contenu, et rien de tout ça n'est envoyé.
	private static func hasOtherDormerSettings() -> Bool {
		guard defaults.object(forKey: installSentKey) == nil,
			let id = Bundle.main.bundleIdentifier,
			let domain = defaults.persistentDomain(forName: id)
		else { return false }
		let system = ["stats.", "NS", "Apple", "com.apple.", "WebKit"]
		return domain.keys.contains { key in !system.contains { key.hasPrefix($0) } }
	}

	private static func utcDay() -> String {
		let f = DateFormatter()
		f.calendar = Calendar(identifier: .gregorian)
		f.locale = Locale(identifier: "en_US_POSIX")
		f.timeZone = TimeZone(identifier: "UTC")
		f.dateFormat = "yyyy-MM-dd"
		return f.string(from: Date())
	}
}
