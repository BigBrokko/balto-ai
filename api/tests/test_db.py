from core.db import embed_text, from_blob, to_blob


def test_embedding():
    text = (
        "Enzo Knol, geboren als Enzo Erkelens (Rolde,[1] 8 juni 1993),"
        " is een Nederlandstalige youtuber, vlogger en stemacteur. Hij brak in 2014 door op YouTube."
        " Zijn hoofdkanaal bereikte in 2026 de mijlpaal van 3 miljoen abonnees. Hiermee is hij een van de succesvolste Nederlandstalige youtubers."
        "[2][3][4][5] Hij is de jongere broer van Milan Knol, die ook enige tijd in de top-10 van populairste Nederlandstalige YouTubekanalen stond.[4]"
    )
    embedding = embed_text(text)
    blob = to_blob(embedding)
    restored_embedding = from_blob(blob)
    assert embedding == restored_embedding, (
        "The restored embedding does not match the original embedding."
    )
