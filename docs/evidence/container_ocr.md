# OCR real na imagem final

Tesseract 5.5.0 leu quatro placas geradas pelo repositório, com cobertura dos campos esperados de 1,0, e uma placa girada. Isso não é uma medida de acurácia em fotografias industriais.

O teste antigo pressupunha que a primeira leitura da placa girada sempre falharia. Essa premissa não vale nesta versão: o motor já consegue lê-la. O teste foi corrigido para exigir leitura real; o ramo de fallback tem teste determinístico próprio. No ensaio Docker, a primeira leitura vazia é injetada e a segunda usa Tesseract real em PSM6. A evidência inicial permanece em container_ocr_initial.json; o resultado final, protocolo e digest estão em container_ocr.json.

Os dois skips da suíte Windows continuam contabilizados como skips. Este ensaio separado cobre os comportamentos OCR no runtime distribuído. Reprodução: `python tools/evaluate_container_ocr.py`.
