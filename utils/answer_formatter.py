# utils/answer_formatter.py
# Intent bazlı mock cevap şablonları
from typing import Dict, Any, List, Optional


def _region_labels(route_info: Dict[str, Any]) -> Dict[str, str]:
    region_raw = (route_info.get("region") or "").lower()

    # ---- SHOULDER ----
    if region_raw.startswith("shoulder") or region_raw in {"shoulder", "gh", "ac"}:
        return {
            "region_tr": "omuz bölgesi",
            "pain_label": "omuz eklemi, rotator cuff ve çevre kas-tendon yapıları",
        }

    # ---- CERVICAL / NECK ----
    if region_raw.startswith("cervical") or region_raw in {"neck"}:
        return {
            "region_tr": "boyun bölgesi",
            "pain_label": "boyun ve ilgili sinir yapıları",
        }

    # ---- LUMBAR / SIJ / HIP ----
    if (
        region_raw.startswith("lumbar")
        or region_raw.startswith("sij")
        or region_raw in {"hip", "groin", "lumbar_radicular"}
    ):
        return {
            "region_tr": "bel / leğen bölgesi",
            "pain_label": "bel ve ilgili sinir yapıları",
        }

    # ---- FALLBACK ----
    return {
        "region_tr": "omurga bölgesi",
        "pain_label": "omurga ve ilgili sinir yapıları",
    }



def _bullets(items: List[str], max_items: int = 3) -> str:
    items = [str(x).strip() for x in items if str(x).strip()]
    if not items:
        return ""
    sliced = items[:max_items]
    return "\n".join(f"• {x}" for x in sliced)


def format_mock_answer(
    intent: str,
    route_info: Dict[str, Any],
    user_query: str,
    protocol_yaml: Optional[Dict[str, Any]] = None,
    evidence: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """
    Gerçek LLM gelene kadar kullanıcıya okunabilir çıktılar üretmek için
    intent bazlı mock cevap şablonu.
    Tek bir string döndürüyor (PowerShell'de güzel akar).
    """

    route_id = route_info.get("route_id", "")
    protocol_id = route_info.get("protocol_id", "")
    labels = _region_labels(route_info)
    region_tr = labels["region_tr"]
    pain_label = labels["pain_label"]

    # ---------- TRIAGE ----------
    if intent == "triage":
        return (
            "🔴 **Acil Değerlendirme Önerisi**\n\n"
            "Anlattığınız şikayetlerde, omurga ve sinir sistemi açısından acil değerlendirme "
            "gerektirebilecek bazı belirtiler (kırmızı bayraklar) olabilir.\n\n"
            "⚠️ Bu sistem tanı koymak veya tedavi önermek için tasarlanmadı.\n"
            "Lütfen en kısa sürede bir acil servise, beyin ve sinir cerrahisi / nöroloji uzmanına "
            "ya da size en yakın sağlık kuruluşuna başvurun.\n\n"
            "Eğer ani güç kaybı, idrar / büyük abdest tutamama, yüksek ateş, kontrolsüz kilo kaybı gibi "
            "bulgular varsa **beklemeden** tıbbi yardım alın."
        )

    # ---------- INFO ----------
    if intent == "info":
        return (
            "📘 **Genel Bilgilendirme**\n\n"
            f"**Sorduğunuz soru:** {user_query}\n\n"
            "Bel, boyun ve omurga ile ilgili bu tür sorularda; disk, eklem, kas ve sinir "
            "sisteminin mekanik davranışları çoğu zaman birlikte rol oynar.\n\n"
            "Buradaki bilgiler sadece genel eğitim amaçlıdır ve kişisel tıbbi değerlendirme yerine geçmez. "
            "Kendi durumunuz için mutlaka hekim veya fizyoterapistinizle görüşün."
        )

    # ---------- SELF (ergonomi / yaşam tarzı) ----------
    if intent == "self":
        return (
            "🪑 **Günlük Hayatta Dikkat Edilmesi Gerekenler (Genel Öneriler)**\n\n"
            "Bel ve boyun bölgesi şikayetlerinde, postür ve ergonomi ayarları çoğu zaman önemli rol oynar:\n\n"
            "• Uzun süre aynı pozisyonda kalmamaya çalışın; 30–40 dakikada bir pozisyon değiştirin.\n"
            "• Masabaşı çalışırken bel boşluğunu küçük bir yastık / bel desteği ile destekleyin.\n"
            "• Ekrana bakarken başın öne doğru sarkmamasına, göz hizasına yakın bir yükseklikte olmasına dikkat edin.\n"
            "• Sandalyede çok öne kayarak veya çok çökmüş pozisyonda oturmaktan kaçının.\n"
            "• Uyurken dizlerin altına ince bir yastık koymak bazı kişilerde bel bölgesini; uygun yastık yüksekliği ise "
            "boyun bölgesini rahatlatabilir.\n\n"
            "Bu öneriler genel bilgilendirme amaçlıdır; kişisel durumunuz için bir uzmana danışmanız en güvenli yoldur."
        )

    # ---------- PROGRAM (protokol bazlı) ----------
    if intent == "program":
        lines: List[str] = []

        # Üst çerçeve
        lines.append(
            "📋 **Genel Fizyoterapi Yaklaşımı (Protokol Çerçevesi)**\n"
            f"Sorunuz, sistem tarafından **{region_tr}** ile ilişkili mekanik bir problem çerçevesinde yorumlandı.\n"
            f"Seçilen protokol kimliği: `{protocol_id}`\n"
        )

        if protocol_yaml:
            title = (protocol_yaml.get("title") or "").strip()
            if title:
                lines.append(f"**Protokol başlığı:** {title}")

            # Seans hedefleri
            goals = protocol_yaml.get("session_goals") or []
            if goals:
                goals_text = _bullets(goals, max_items=4)
                if goals_text:
                    lines.append(
                        "🎯 **Bu protokolün ana hedefleri (özet):**\n" + goals_text
                    )

            # Doz / sıklık bilgisi
            dose = protocol_yaml.get("dose") or {}
            dose_parts: List[str] = []
            spw = dose.get("sessions_per_week")
            if spw:
                dose_parts.append(f"Haftalık seans: {spw}")
            sess_dur = dose.get("session_duration")
            if sess_dur:
                dose_parts.append(f"Seans süresi: {sess_dur}")
            prog_dur = dose.get("program_duration")
            if prog_dur:
                dose_parts.append(f"Program süresi: {prog_dur}")

            if dose_parts:
                lines.append("⏱️ **Tahmini doz / sıklık:** " + " | ".join(dose_parts))

            # Aşamalı ilerleme (steps)
            steps = protocol_yaml.get("steps") or []
            if steps:
                step_lines: List[str] = []
                for step in steps[:3]:  # ilk 2–3 seviye yeterli
                    level = step.get("level")
                    name = (step.get("name") or "").strip()
                    if not name:
                        continue
                    if level is not None:
                        prefix = f"- Seviye {level}: "
                    else:
                        prefix = "- "
                    step_lines.append(prefix + name)
                if step_lines:
                    lines.append(
                        "🧩 **Aşamalı ilerleme planı (kısaltılmış):**\n"
                        + "\n".join(step_lines)
                    )

            # Eğitim başlıkları
            edu = protocol_yaml.get("education") or {}
            key_points = edu.get("key_points") or []
            kp_text = _bullets(key_points, max_items=4)
            if kp_text:
                lines.append("🧠 **Eğitimden öne çıkan noktalar:**\n" + kp_text)

            # Güvenlik notları
            safety_notes = protocol_yaml.get("safety_notes") or []
            safety_text = _bullets(safety_notes, max_items=4)
            if safety_text:
                lines.append("⚠️ **Dikkat edilmesi gerekenler:**\n" + safety_text)

        # Her durumda geçerli genel çerçeve
        lines.append(
            "📌 **Bu ne anlama geliyor?**\n"
            f"Bu çerçeve, şikâyetlerinizin büyük olasılıkla **pozisyona ve yüke göre değişen, "
            f"{pain_label} ile ilişkili mekanik bir problem** olduğunu düşündüren bir yaklaşımı temsil eder.\n"
            "Bu bir tanı değildir; klinik değerlendirme yerine geçmez.\n"
        )

        lines.append(
            "✅ **Genel prensipler (özet):**\n"
            "• Ağrıyı belirgin şekilde artıran hareketlerde yükü yavaş ve kontrollü artırmak gerekir.\n"
            "• Ağrıyı rahatlatan pozisyon ve hareketleri gün içine küçük dozlarda yaymak çoğu kişide faydalıdır.\n"
            "• Ani güç kaybı, yaygın uyuşma, idrar/büyük abdest kontrolünde bozulma gibi bulgularda kendi kendine "
            "egzersiz yükünü artırmak yerine **acil tıbbi değerlendirme** gerekir.\n"
        )

        lines.append(
            "🔎 Bu yanıt, bilimsel kaynaklardan beslenen genel bir çerçevedir; **tanı koymaz ve tedavi reçetesi vermez**.\n"
            "Kendi durumunuz için mutlaka hekim veya fizyoterapistten yüz yüze değerlendirme almanız gerekir."
        )

        return "\n\n".join(lines)

    # ---------- Genel fallback ----------
    return (
        "ℹ️ Sorduğunuz ifade sistemde tanımlı bir kategoriye tam olarak oturmadı.\n\n"
        "Genel olarak, bel, boyun ve omurga şikayetlerinde ani başlayan kuvvet kaybı, idrar/büyük abdest "
        "kontrolünde bozulma, yüksek ateş, kontrolsüz kilo kaybı gibi bulgular varsa acil tıbbi değerlendirme "
        "gerektiğini unutmayın.\n\n"
        "Diğer durumlarda ise, fizyoterapist veya hekim eşliğinde detaylı bir değerlendirme en güvenli yoldur."
    )
