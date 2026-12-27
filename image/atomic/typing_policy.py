"""Field policy shared by the Qt session and the GTK touch keyboard."""
import re


def sym_binding(inputs, device_id="", code="194"):
    """Bind only the Keys typing device. Sway uses evdev codes plus eight."""
    if not re.fullmatch(r"[0-9]{1,3}", code) or not 1 <= int(code) <= 767:
        return None
    # Sway can bind an explicit board identifier before it is connected.
    if not device_id:
        device_id = next((item.get("identifier") for item in inputs
                          if item.get("type") == "keyboard" and "libinput" in item
                          and item.get("name") == "Maple Keys keyboard"), "")
    if not re.fullmatch(r"[0-9]+:[0-9]+:[a-zA-Z0-9_.:-]+", device_id or ""):
        return None
    return f"bindcode --no-repeat --input-device={device_id} {int(code) + 8} nop mapl-sym"


def hardware_keyboard(inputs):
    # Only libinput devices represent hardware on Sway. Exclude media buttons.
    return any(device.get("type") == "keyboard" and "libinput" in device
               and not re.search(r"power button|sleep button|video bus|gpio[- ]keys|"
                                 r"consumer control|system control|hotkeys|volume keys|"
                                 r"headset|virtual keyboard|wtype", device.get("name", ""), re.I)
               for device in inputs)


def wayland_options(purpose, hint, empty):
    # zwp_text_input_v3.content_purpose and .content_hint
    private = bool(hint & (64 | 128)) or purpose in (8, 9)
    mode = {2: "digits", 3: "number", 4: "tel", 5: "url", 6: "email", 9: "digits"}.get(purpose, "text")
    prose = purpose in (0, 1, 7) and not private
    return dict(mode=mode, private=private, predict=prose and bool(hint & 3),
                capitalize=prose and not (hint & 8) and bool(hint & 4),
                initial=bool(empty), upper=bool(hint & 16) and not private)


WORDS = {
    "EN": """the they there their thanks thank that this these those then think today tomorrow tonight
        time together team text you your yours yourself yes yesterday year we will welcome weekend
        week when where what why with would work working want who world well weather walk walking
        have has had hello help here happy home how hope hear heading hi good great going getting
        get give go morning meeting meet message map maple maybe more much make my me minute
        minutes might need now new next night never no of on our one only or other over please
        phone people place plan plans project photo pictures can could call coming come check
        see soon send sent same some sorry sounds should sure still start something so such
        at and are about after afternoon again all also any around as ask back before but by
        bring be been best because day do did down dinner done evening everyone email every
        for from find first file free friend family fine finish later let look love like last
        location lunch leave in if it is into just know keep really ready right read remember
        running reply up under very visit via out okay take talk taking tell to two us use
        centre centres colour colours favourite favourites behaviour neighbour neighbourhood
        honour humour labour traveller travelled cancelled grey metre litre theatre""".split(),
    "FR": """le la les leur leurs lui là lundi lire livre lien longtemps un une université
        des demain depuis dans donc deux déjeuner déjà de dernier du demander dire dossier disponible
        bonjour bonne bonsoir bon beaucoup bien bientôt bienvenue bureau besoin merci maintenant
        matin maison message monde mon mes ma même mais midi mardi mercredi mieux moi maman
        salut semaine soir sommes sur suis son sans samedi savoir santé seulement ça ceci cette
        chez ce comme comment avec avez au aussi après avant alors ami amis aller avoir année
        aujourd'hui à être était été écrire école équipe encore et est elle elles entre ensemble
        nous notre nouveau nouvelle nouvelles ne non nom ou oui où on ordinateur pour plus
        possible pas par parler peux pense peut photo prochaine prochain projet prendre partir
        je jeudi jour journée juste jolie jamais ici il ils heure heureux hier très tout tous
        ton toi tu toujours temps travail trouver téléphone vite venir vendredi vous votre vos
        voir voiture va vais ville que qui quand quel quelle quelque rendez retour réunion
        regarder reste rien répondre reçu dimanche si faire fichier faut famille fin fois""".split()
}


class Predictions:
    """Only retain a short prefix typed on this panel in this editor."""
    def __init__(self, language, options):
        self.language = language
        self.enabled = options["predict"] and not options["private"]
        self.capitalize = options["capitalize"] and not options["private"]
        self.prefix = ""
        self.pending_stop = False

    def typed(self, text):
        if self.enabled:
            if text == "⌫":
                self.prefix = self.prefix[:-1]
            elif text.isalpha():
                self.prefix = (self.prefix + text)[-32:]
            else:
                self.prefix = ""
        if not self.capitalize:
            return False
        shift = text == "↵" or (self.pending_stop and text == " ")
        self.pending_stop = text in (".", "!", "?")
        return shift

    def candidates(self):
        prefix = self.prefix.lower()
        if not prefix:
            return []
        choices = dict.fromkeys(word for word in WORDS[self.language]
                                if word.startswith(prefix) and word != prefix)
        return [self.prefix + word[len(prefix):] for word in list(choices)[:3]]
