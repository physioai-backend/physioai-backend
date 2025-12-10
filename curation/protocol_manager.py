from pathlib import Path
from typing import Dict, Any
import yaml

# Bu dosya: rag_api/curation/protocol_manager.py
BASE_DIR = Path(__file__).resolve().parent
PROTO_ROOT = BASE_DIR / "protocols"

# id → dosya adı eşlemesi
# Eski LUMBAR / SIJ / HIP protokolleri + yeni CERVICAL protokolleri
_ID_TO_FILE = {
    # ---- LUMBAR / LBP ----
    "lbp_acute_mdt_extension.v1.3":              "lbp_acute_mdt_extension.yaml",
    "lbp_radicular_noi_glider.v1.3":             "lbp_radicular_noi_glider.yaml",
    "lbp_radicular_high_irritability.v1.3":      "lbp_radicular_high_irritability.yaml",
    "lbp_mdt_postural_syndrome.v1.3":            "lbp_mdt_postural_syndrome.yaml",
    "lbp_lateral_mdt_preference.v1.3":           "lbp_lateral_mdt_preference.yaml",
    "lbp_flexion_mdt_preference.v1.3":           "lbp_flexion_mdt_preference.yaml",
    "lbp_neutral_mdt_motorcontrol_hybrid.v1.3":  "lbp_neutral_mdt_motorcontrol_hybrid.yaml",
    "lbp_chronic_graded_exposure.v1.3":          "lbp_chronic_graded_exposure.yaml",
    "lbp_chronic_stabilization_mdt_hybrid.v1.3": "lbp_chronic_stabilization_mdt_hybrid.yaml",
    "lbp_facet_pattern_mdt_hybrid.v1.3":         "lbp_facet_pattern_mdt_hybrid.yaml",
    "lbp_subacute_dns_core.v1.3":                "lbp_subacute_dns_core.yaml",
    "lbp_hip_differentiation.v1.3":              "lbp_hip_differentiation.yaml",

    # Neural tension – eski v1.0 + yeni v1.3 aynı dosyaya map
    "lbp_neural_tension_slump.v1.0":             "lbp_neural_tension_slump.yaml",
    "lbp_neural_tension_slump.v1.3":             "lbp_neural_tension_slump.yaml",

    "lbp_neural_tension_slr.v1.0":               "lbp_neural_tension_slr.yaml",
    "lbp_neural_tension_slr.v1.3":               "lbp_neural_tension_slr.yaml",

    "lbp_neural_tension_femoral.v1.0":           "lbp_neural_tension_femoral.yaml",
    "lbp_neural_tension_femoral.v1.3":           "lbp_neural_tension_femoral.yaml",

    # ✅ Extension preference (router’da var)
    "lbp_extension_preference.v1.3":             "lbp_extension_preference.yaml",

    # ✅ Spinal stenoz ve yeni tendinopatiler
    "lbp_spinal_stenosis_flexion_program.v1.0":  "lbp_spinal_stenosis_flexion_program.yaml",
    "lbp_proximal_hamstring_tendinopathy.v1.0":  "lbp_proximal_hamstring_tendinopathy.yaml",

    # Glute med: router’daki id ile birebir
    "lbp_glute_med_tendinopathy.v1.0":           "lbp_glute_med_tendinopathy.yaml",
    "lbp_glute_med_minimus_tendinopathy.v1.0":   "lbp_glute_med_tendinopathy.yaml",

    "lbp_hip_abductor_motor_control.v1.0":       "lbp_hip_abductor_motor_control.yaml",

    # ✅ MDT dysfunction syndrome
    "lbp_mdt_dysfunction_syndrome.v1.3":         "lbp_mdt_dysfunction_syndrome.yaml",

    # ✅ Chronic lordosis / hip flexor inhibition
    "lbp_chronic_lordosis_hip_flexor_inhibition.v1.3":
        "lbp_chronic_lordosis_hip_flexor_inhibition.yaml",

    # ---- SIJ / GLUTEAL / POSTERIOR CHAIN ----
    "piriformis_gluteal_sciatic_entrapment.v1.0": "piriformis_gluteal_sciatic_entrapment.yaml",
    "piriformis_gluteal_sciatic_entrapment.v1.3": "piriformis_gluteal_sciatic_entrapment.yaml",

    "hamstring_vs_neural_tension_diff.v1.2":      "hamstring_vs_neural_tension_diff.yaml",
    "high_hamstring_region_diff.v1.3":            "high_hamstring_region_diff.yaml",
    "ql_glute_med_sij_diff.v1.3":                 "ql_glute_med_sij_diff.yaml",
    "sij_mdt_motorcontrol_hybrid.v1.3":           "sij_mdt_motorcontrol_hybrid.yaml",

    # ✅ Gebelik ilişkili SIJ
    "sij_pregnancy_related_motorcontrol.v1.0":    "sij_pregnancy_related_motorcontrol.yaml",

    # ---- HIP / GROIN / IR ----
    "hip_flexor_vs_lumbar_extension_pattern.v1.3": "hip_flexor_vs_lumbar_extension_pattern.yaml",
    "groin_pain_diff_adductor_pubis_fai.v1.3":     "groin_pain_diff_adductor_pubis_fai.yaml",
    "hird_fai_capsule_motor_diff.v1.3":            "hird_fai_capsule_motor_diff.yaml",

    # ---- CERVICAL / NECK ----
    "neck_mdt_postural.v1.0":                 "neck_mdt_postural.v1.0.yaml",
    "neck_radiating_pain_radiculopathy.v1.0": "neck_radiating_pain_radiculopathy.yaml",
    "csp_mdt_derangement_unilateral.v1.0":    "csp_mdt_derangement_unilateral.yaml",
    "csp_neural_tension_ulnt1_median.v1.0":   "csp_neural_tension_ulnt1_median.yaml",
    "csp_facet_joint_pattern.v1.0":           "csp_facet_joint_pattern.yaml",
    "neck_headache_cervicogenic.v1.0":        "neck_headache_cervicogenic.yaml",
    "neck_movement_coordination_wad.v1.0":    "neck_movement_coordination_wad.yaml",
    "csp_upper_cervical_dysfunction.v1.0":    "csp_upper_cervical_dysfunction.yaml",
    "neck_mobility_deficit.v1.0":             "neck_mobility_deficit.yaml",

    # ---- SHOULDER ----
    # Buradaki dosya adlarını sen nasıl kaydettiysen ona göre değiştir.
    "shoulder_impingement_rc_tendinopathy.v1.0":
        "shoulder_impingement_rc_tendinopathy.v1.0.yaml",
    "shoulder_adhesive_capsulitis.v1.0":
        "shoulder_adhesive_capsulitis.v1.0.yaml",
    "shoulder_ac_joint_vs_subacromial.v1.0":
        "shoulder_ac_joint_vs_subacromial.v1.0.yaml",
    "shoulder_scapular_dyskinesis.v1.0":
        "shoulder_scapular_dyskinesis.v1.0.yaml",
       "shoulder_instability_master.v1.0":
        "shoulder_instability_master.yaml",
}

def load_protocol(protocol_id: str) -> Dict[str, Any]:
    """
    Router'dan gelen protocol_id'ye göre ilgili YAML dosyasını yükler.

    Çalışma mantığı:

    1) Eğer protocol_id, _ID_TO_FILE içinde varsa:
       - İlgili dosya adını kullanır (ör: 'lbp_acute_mdt_extension.v1.3'
         → 'lbp_acute_mdt_extension.yaml').

    2) Mapping'de yoksa:
       - protocol_id + '.yaml' adında bir dosya olduğunu varsayar
         (ör: 'neck_custom_pattern.v1.0' → 'neck_custom_pattern.v1.0.yaml').

    3) Bu dosya adını PROTO_ROOT altında tüm alt klasörlerde (lumbar, cervical, hip, ...)
       rglob ile arar.

    4) Hâlâ bulunamazsa:
       - Son çare olarak tüm *.yaml dosyalarını açar ve içindeki
         "id" veya "pattern_name" alanı protocol_id'ye eşit olan dosyayı arar.

    Hiçbir şekilde eşleşme bulunamazsa FileNotFoundError fırlatır.
    """
    # 1) Önce mapping'den dene
    filename = _ID_TO_FILE.get(protocol_id)

    # 2) Mapping yoksa, protocol_id + ".yaml" varsayımı
    if filename is None:
        filename = f"{protocol_id}.yaml"

    # 3) Bu dosya adını tüm alt klasörlerde ara
    matches = list(PROTO_ROOT.rglob(filename))

    # 4) Hiç bulunmazsa, YAML içindeki "id" / "pattern_name" alanına göre tara
    if not matches:
        for path in PROTO_ROOT.rglob("*.yaml"):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
            except Exception:
                # Bozuk dosya vs. varsa sessizce geç
                continue

            yaml_id = data.get("id") or data.get("pattern_name")
            if yaml_id == protocol_id:
                matches = [path]
                break

    if not matches:
        raise FileNotFoundError(
            f"Protocol '{protocol_id}' not found under {PROTO_ROOT}"
        )

    # İlk eşleşmeyi kullan (normalde tek olmalı)
    path = matches[0]

    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
