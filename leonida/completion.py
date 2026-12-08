"""Soglie per il completamento al 100% (dataset GTA6Maps, CC BY 4.0).

Sono dati della community "verificati dopo l'uscita" secondo la fonte: il bot li cita sempre
con la fonte, non li presenta come ufficiali.
"""
from __future__ import annotations

import json
from pathlib import Path

# categoria del bot -> nomi delle voci nel file di GTA6Maps
CATEGORY_TO_THRESHOLDS = {
    "fenicotteri": ["Cocaine Flamingos"],
    "carte": ["Collectible Card Sets"],
    "waink": ["WAiNK Landmark Scans"],
    "acrobazie": ["Combined Stunts"],
    "basejump": ["Combined Stunts"],
    "knife": ["Combined Stunts"],
    "ponti": ["Combined Stunts"],
    "subacquei": ["Underwater Discoveries"],
    "riviste": ["Magazines, Books & Comics"],
    "meditazione": ["Meditation Spots"],
    "canestri": ["Basketball Hoops"],
    "droni": ["Drone Time Trials"],
    "poligono": ["Shooting Range Gold Medals"],
    "gang": ["Gang Operations"],
    "banche": ["Bank Jobs"],
    "payday": ["Payday Loan Jobs"],
    "smash": ["Smash 'n' Grabs"],
    "rapine": ["Convenience Store Stick Ups"],
    "caccia": ["Bret's Hunting Questline", "Animals Studied (Binoculars)"],
    "bret": ["Bret's Hunting Questline"],
    "veicoli": ["Vehicles Scanned (WAiNK)"],
}

IT_NAMES = {
    "Main Story Missions": "missioni della storia",
    "Gang Operations": "operazioni gang",
    "Bank Jobs": "colpi in banca",
    "Payday Loan Jobs": "lavori payday loan",
    "Smash 'n' Grabs": "smash 'n' grab",
    "Convenience Store Stick Ups": "rapine ai minimarket",
    "Collectible Card Sets": "set di carte collezionabili",
    "Cocaine Flamingos": "fenicotteri della cocaina",
    "WAiNK Landmark Scans": "scansioni WAiNK di luoghi",
    "Combined Stunts": "acrobazie (salti, base jump, knife flight, sotto i ponti)",
    "Underwater Discoveries": "scoperte subacquee",
    "Magazines, Books & Comics": "riviste, libri e fumetti",
    "Meditation Spots": "punti di meditazione",
    "Vehicles Scanned (WAiNK)": "veicoli scansionati (WAiNK)",
    "Animals Studied (Binoculars)": "animali studiati col binocolo",
    "Bret's Hunting Questline": "missioni di caccia di Bret",
    "Basketball Hoops": "canestri",
    "Drone Time Trials": "prove a tempo con drone",
    "Shooting Range Gold Medals": "ori al poligono",
}
BREAKDOWN_IT = {"stunt_jumps": "salti", "base_jumps": "base jump", "knife_flights": "knife flight",
                "under_the_bridge": "sotto i ponti"}


class Completion:
    def __init__(self, data: dict | None):
        self.data = data or {}
        self.by_name = {t["category"]: t for t in self.data.get("thresholds", [])}

    @classmethod
    def load(cls, path: str | Path | None) -> "Completion":
        if path and Path(path).exists():
            return cls(json.loads(Path(path).read_text(encoding="utf-8")))
        return cls(None)

    def __bool__(self) -> bool:
        return bool(self.by_name)

    @property
    def source(self) -> str:
        return f"GTA6Maps ({self.data.get('canonical_site', 'gta6maps.io')}), CC BY 4.0, aggiornato {self.data.get('updated', '?')}"

    @staticmethod
    def _line(t: dict) -> str:
        name = IT_NAMES.get(t["category"], t["category"])
        req, tot = t.get("required_for_100"), t.get("total_in_game")
        s = f"{name}: per il 100% ne servono {req}" + (f" su {tot}" if tot and tot != req else "")
        if t.get("total_items"):
            s += f" ({t['total_items']} carte in tutto)"
        if t.get("trophy_threshold"):
            s += f"; trofeo a {t['trophy_threshold']}"
        if t.get("breakdown"):
            s += " [" + ", ".join(f"{BREAKDOWN_IT.get(k, k)} {v}" for k, v in t["breakdown"].items()) + "]"
        return s

    def line(self, name: str) -> str | None:
        """Testo italiano della soglia con quel nome (come nel file GTA6Maps), None se assente."""
        t = self.by_name.get(name)
        return self._line(t) if t else None

    def for_category(self, key: str | None) -> list[str]:
        return [self._line(self.by_name[n]) for n in CATEGORY_TO_THRESHOLDS.get(key or "", [])
                if n in self.by_name]

    def overview(self) -> list[str]:
        lines = [f"Completamento 100% (trofeo \"{self.data.get('trophy_name', '?')}\"):"]
        lines += ["- " + self._line(t) for t in self.data.get("thresholds", [])]
        if self.data.get("missable_items") is False:
            lines.append("Secondo la fonte non ci sono oggetti perdibili.")
        if self.data.get("in_game_checklist_unlock"):
            lines.append(f"Checklist nel gioco: {self.data['in_game_checklist_unlock']}")
        return lines
