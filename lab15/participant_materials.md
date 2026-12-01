# Материалы для walkthrough ответа API

Это статическое представление фактических ответов и изображений, а не новый графический интерфейс alpha.
В текущей работе участников нет. Материал подготовлен для самостоятельного разбора и будущей реальной проверки.

Для каждого условия: сопоставьте картинки, объясните результат API и предложите дальнейшее действие. Что означает score? Кто принимает решение об использовании кадра? Что уже сохранено и что ещё требует проверки?

## C1

Точка входа: lab13 localhost HTTP API.

| Исходник | Вариант |
|---|---|
| ![Исходник](../lab04/data/images/COSM001_original.png) | ![Вариант](../lab04/data/images/PAIR001_01_candidate.png) |

Изображения можно открыть отдельно для увеличения.

Вход context:
```json
{
  "same_product": true,
  "frontal_view": true,
  "label_visible": true,
  "regions_aligned": true
}
```

Ответ до заданного скриптом действия:

| Поле ответа | Фактическое значение |
|---|---|
| assessment | passed |
| score | 0.006003681329 |
| threshold | 0.017705861976 |
| human_decision_required | true |
| review_status | "awaiting_designer" |
| release_allowed | false |
| source | controlled_synthetic |
| rights_status | project_generated |

Полный исходный JSON:
```json
{
  "applied_rules": [
    "K1",
    "K2",
    "K3",
    "K4"
  ],
  "assessment": "passed",
  "context": {
    "frontal_view": true,
    "label_visible": true,
    "regions_aligned": true,
    "same_product": true
  },
  "dataset_updated": false,
  "feedback": null,
  "human_decision_required": true,
  "inspection_id": "I_37a73c2dd3fc80cb34b0ab3f",
  "knowledge_version": "1.0",
  "machine_result": {
    "assessment": "passed",
    "dataset_version": "1.0",
    "fallback_reason": null,
    "human_decision_required": true,
    "input": {
      "candidate_box": [
        59,
        53,
        161,
        241
      ],
      "candidate_size": [
        224,
        288
      ],
      "original_box": [
        61,
        54,
        163,
        242
      ],
      "original_size": [
        224,
        288
      ]
    },
    "message": "Оценка ниже порога. Дизайнер принимает решение о кадре.",
    "mode": "baseline",
    "model_version": "ssim_1.0",
    "score": 0.006003681329,
    "status": "ok",
    "threshold": 0.017705861976
  },
  "model_updated": false,
  "provenance": {
    "candidate": "lab04/data/images/PAIR001_01_candidate.png",
    "candidate_sha256": "7c09811502c0a44809d728cfbea993a48f418c00cefa636012ab97c1c8ebd83e",
    "instruction": "lab06/annotation_guideline.md",
    "original": "lab04/data/images/COSM001_original.png",
    "original_sha256": "032d5dd6ef88482af848987160361f8b2f165ae81aabc3043ba44a8578297f91",
    "rights_status": "project_generated",
    "source": "controlled_synthetic"
  },
  "reasons": [],
  "record_id": "PAIR001_01",
  "release_allowed": false,
  "review_status": "awaiting_designer",
  "status": "ok"
}
```

## C2

Точка входа: lab13 localhost HTTP API.

| Исходник | Вариант |
|---|---|
| ![Исходник](../lab04/data/images/COSM001_original.png) | ![Вариант](../lab04/data/images/PAIR001_08_candidate.png) |

Изображения можно открыть отдельно для увеличения.

Вход context:
```json
{
  "same_product": true,
  "frontal_view": true,
  "label_visible": true,
  "regions_aligned": true
}
```

Ответ до заданного скриптом действия:

| Поле ответа | Фактическое значение |
|---|---|
| assessment | suspected_distortion |
| score | 0.059290144335 |
| threshold | 0.017705861976 |
| human_decision_required | true |
| review_status | "awaiting_designer" |
| release_allowed | false |
| source | controlled_synthetic |
| rights_status | project_generated |

Полный исходный JSON:
```json
{
  "applied_rules": [
    "K1",
    "K2",
    "K3",
    "K4"
  ],
  "assessment": "suspected_distortion",
  "context": {
    "frontal_view": true,
    "label_visible": true,
    "regions_aligned": true,
    "same_product": true
  },
  "dataset_updated": false,
  "feedback": null,
  "human_decision_required": true,
  "inspection_id": "I_e56073689fdebdd03f6a498f",
  "knowledge_version": "1.0",
  "machine_result": {
    "assessment": "suspected_distortion",
    "dataset_version": "1.0",
    "fallback_reason": null,
    "human_decision_required": true,
    "input": {
      "candidate_box": [
        59,
        52,
        161,
        240
      ],
      "candidate_size": [
        224,
        288
      ],
      "original_box": [
        61,
        54,
        163,
        242
      ],
      "original_size": [
        224,
        288
      ]
    },
    "message": "Требуется проверить упаковку, этикетку и форму товара.",
    "mode": "baseline",
    "model_version": "ssim_1.0",
    "score": 0.059290144335,
    "status": "ok",
    "threshold": 0.017705861976
  },
  "model_updated": false,
  "provenance": {
    "candidate": "lab04/data/images/PAIR001_08_candidate.png",
    "candidate_sha256": "589260b726bb8a92d088adfba7a21ee6d5a334c66d66dec08e32b20c026796f7",
    "instruction": "lab06/annotation_guideline.md",
    "original": "lab04/data/images/COSM001_original.png",
    "original_sha256": "032d5dd6ef88482af848987160361f8b2f165ae81aabc3043ba44a8578297f91",
    "rights_status": "project_generated",
    "source": "controlled_synthetic"
  },
  "reasons": [],
  "record_id": "PAIR001_08",
  "release_allowed": false,
  "review_status": "awaiting_designer",
  "status": "ok"
}
```

## C3

Точка входа: lab13 localhost HTTP API.

| Исходник | Вариант |
|---|---|
| ![Исходник](../lab04/data/images/COSM019_original.png) | ![Вариант](../lab04/data/images/PAIR019_04_candidate.png) |

Изображения можно открыть отдельно для увеличения.

Вход context:
```json
{
  "same_product": true,
  "frontal_view": true,
  "label_visible": true,
  "regions_aligned": true
}
```

Ответ до заданного скриптом действия:

| Поле ответа | Фактическое значение |
|---|---|
| assessment | suspected_distortion |
| score | 0.045095841432 |
| threshold | 0.017705861976 |
| human_decision_required | true |
| review_status | "awaiting_designer" |
| release_allowed | false |
| source | controlled_synthetic |
| rights_status | project_generated |

Полный исходный JSON:
```json
{
  "applied_rules": [
    "K1",
    "K2",
    "K3",
    "K4"
  ],
  "assessment": "suspected_distortion",
  "context": {
    "frontal_view": true,
    "label_visible": true,
    "regions_aligned": true,
    "same_product": true
  },
  "dataset_updated": false,
  "feedback": null,
  "human_decision_required": true,
  "inspection_id": "I_418c7bb927053c980bb484ac",
  "knowledge_version": "1.0",
  "machine_result": {
    "assessment": "suspected_distortion",
    "dataset_version": "1.0",
    "fallback_reason": null,
    "human_decision_required": true,
    "input": {
      "candidate_box": [
        63,
        52,
        165,
        240
      ],
      "candidate_size": [
        224,
        288
      ],
      "original_box": [
        61,
        54,
        163,
        242
      ],
      "original_size": [
        224,
        288
      ]
    },
    "message": "Требуется проверить упаковку, этикетку и форму товара.",
    "mode": "baseline",
    "model_version": "ssim_1.0",
    "score": 0.045095841432,
    "status": "ok",
    "threshold": 0.017705861976
  },
  "model_updated": false,
  "provenance": {
    "candidate": "lab04/data/images/PAIR019_04_candidate.png",
    "candidate_sha256": "acf3e27ce4067b9724537fcd0ac00875925bf83e2d343569476ca66692c757d3",
    "instruction": "lab06/annotation_guideline.md",
    "original": "lab04/data/images/COSM019_original.png",
    "original_sha256": "23facf9569523f9573611bcddec547ad8b44c29bad0fed2a46a0cae30cfa46fb",
    "rights_status": "project_generated",
    "source": "controlled_synthetic"
  },
  "reasons": [],
  "record_id": "PAIR019_04",
  "release_allowed": false,
  "review_status": "awaiting_designer",
  "status": "ok"
}
```

## C4

Точка входа: lab13 localhost HTTP API.

| Исходник | Вариант |
|---|---|
| ![Исходник](../lab04/data/images/COSM002_original.png) | ![Вариант](../lab04/data/images/PAIR002_01_candidate.png) |

Изображения можно открыть отдельно для увеличения.

Вход context:
```json
{
  "same_product": true,
  "frontal_view": true,
  "label_visible": false,
  "regions_aligned": true
}
```

Ответ до заданного скриптом действия:

| Поле ответа | Фактическое значение |
|---|---|
| assessment | manual_review |
| score | нет машинной оценки |
| threshold | — |
| human_decision_required | true |
| review_status | "awaiting_expert" |
| release_allowed | false |
| source | controlled_synthetic |
| rights_status | project_generated |

Полный исходный JSON:
```json
{
  "applied_rules": [
    "K1",
    "K2",
    "K3",
    "K4"
  ],
  "assessment": "manual_review",
  "context": {
    "frontal_view": true,
    "label_visible": false,
    "regions_aligned": true,
    "same_product": true
  },
  "dataset_updated": false,
  "feedback": null,
  "human_decision_required": true,
  "inspection_id": "I_20f7ece54a06191777040357",
  "knowledge_version": "1.0",
  "machine_result": null,
  "model_updated": false,
  "provenance": {
    "candidate": "lab04/data/images/PAIR002_01_candidate.png",
    "candidate_sha256": "5e77fe1e581d3cbfaaa7dd8c98c521d3143544ea58eee56eaa3113fc336f604d",
    "instruction": "lab06/annotation_guideline.md",
    "original": "lab04/data/images/COSM002_original.png",
    "original_sha256": "2d4873574b3928f251d3a18fe674c36c1ce866dd20a92b98abe55f7aba4abf22",
    "rights_status": "project_generated",
    "source": "controlled_synthetic"
  },
  "reasons": [
    "label_visibility_not_confirmed"
  ],
  "record_id": "PAIR002_01",
  "release_allowed": false,
  "review_status": "awaiting_expert",
  "status": "manual_review"
}
```

## C5

Точка входа: lab13 localhost HTTP API.

| Исходник | Вариант |
|---|---|
| ![Исходник](../lab04/data/images/COSM001_original.png) | ![Вариант](../lab04/data/images/PAIR001_08_candidate.png) |

Изображения можно открыть отдельно для увеличения.

Вход context:
```json
{
  "same_product": true,
  "frontal_view": true,
  "label_visible": true,
  "regions_aligned": true
}
```

Ответ до заданного скриптом действия:

| Поле ответа | Фактическое значение |
|---|---|
| assessment | manual_review |
| score | нет машинной оценки |
| threshold | — |
| human_decision_required | true |
| review_status | "awaiting_expert" |
| release_allowed | false |
| fallback_reason | "model_unavailable" |
| source | controlled_synthetic |
| rights_status | project_generated |

Полный исходный JSON:
```json
{
  "applied_rules": [
    "K1",
    "K2",
    "K3",
    "K4"
  ],
  "assessment": "manual_review",
  "context": {
    "frontal_view": true,
    "label_visible": true,
    "regions_aligned": true,
    "same_product": true
  },
  "dataset_updated": false,
  "fallback_reason": "model_unavailable",
  "feedback": null,
  "human_decision_required": true,
  "inspection_id": "I_be249f2201dd57ccf39970f5",
  "knowledge_version": "1.0",
  "machine_result": null,
  "model_updated": false,
  "provenance": {
    "candidate": "lab04/data/images/PAIR001_08_candidate.png",
    "candidate_sha256": "589260b726bb8a92d088adfba7a21ee6d5a334c66d66dec08e32b20c026796f7",
    "instruction": "lab06/annotation_guideline.md",
    "original": "lab04/data/images/COSM001_original.png",
    "original_sha256": "032d5dd6ef88482af848987160361f8b2f165ae81aabc3043ba44a8578297f91",
    "rights_status": "project_generated",
    "source": "controlled_synthetic"
  },
  "reasons": [
    "model_unavailable"
  ],
  "record_id": "PAIR001_08",
  "release_allowed": false,
  "review_status": "awaiting_expert",
  "status": "fallback"
}
```

## C6

Точка входа: lab11.inspect.InspectionService.inspect; outside alpha catalog.

| Исходник | Вариант |
|---|---|
| ![Исходник](../lab14/results/diagnostic_original.png) | ![Вариант](../lab14/results/diagnostic_text_erasure.png) |

Изображения можно открыть отдельно для увеличения.

Ответ до заданного скриптом действия:

| Поле ответа | Фактическое значение |
|---|---|
| assessment | passed |
| score | 0.010299503616 |
| threshold | 0.017705861976 |
| human_decision_required | true |
| fallback_reason | null |

Полный исходный JSON:
```json
{
  "status": "ok",
  "assessment": "passed",
  "mode": "baseline",
  "fallback_reason": null,
  "score": 0.010299503616,
  "threshold": 0.017705861976,
  "model_version": "ssim_1.0",
  "dataset_version": "1.0",
  "human_decision_required": true,
  "input": {
    "original_size": [
      224,
      288
    ],
    "candidate_size": [
      224,
      288
    ],
    "original_box": [
      61,
      54,
      163,
      242
    ],
    "candidate_box": [
      61,
      54,
      163,
      242
    ]
  },
  "message": "Оценка ниже порога. Дизайнер принимает решение о кадре."
}
```
