from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "pilots" / "balmis-es"
ASSETS = [
    {"title": "Plano de Manila (LOC 91683652)", "license": "Public domain", "artist": "Pedro Rivelles", "source_page": "https://commons.wikimedia.org/wiki/File:Plano_de_Manila,_este_plano_contiene_una_pte._de_la_Ya._de_Lubzon_y_otra_de_la_de_Mindoro_y_en_la_primero_esta,_la_Bah%C3%ADa_de_Manila_cituada_en_desta_ciudad_en_los_14_gs._30_ms._N._y_longd._de_135_gs._LOC_91683652.jpg", "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6f/Plano_de_Manila%2C_este_plano_contiene_una_pte._de_la_Ya._de_Lubzon_y_otra_de_la_de_Mindoro_y_en_la_primero_esta%2C_la_Bah%C3%ADa_de_Manila_cituada_en_desta_ciudad_en_los_14_gs._30_ms._N._y_longd._de_135_gs._LOC_91683652.jpg/1920px-thumbnail.jpg"},
    {"title": "Edward Jenner by James Northcote", "license": "Public domain", "artist": "James Northcote", "source_page": "https://commons.wikimedia.org/wiki/File:Edward_Jenner_by_James_Northcote.jpg", "url": "https://upload.wikimedia.org/wikipedia/commons/8/85/Edward_Jenner_by_James_Northcote.jpg"},
    {"title": "Francisco J. Balmis", "license": "CC BY 2.0", "artist": "Philipp von Kapff", "source_page": "https://commons.wikimedia.org/wiki/File:Francisco_J._Balmis_(49918891388).jpg", "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cd/Francisco_J._Balmis_%2849918891388%29.jpg/1920px-Francisco_J._Balmis_%2849918891388%29.jpg"},
    {"title": "Monumento a Isabel Zendal", "license": "CC BY-SA 4.0", "artist": "Jglamela", "source_page": "https://commons.wikimedia.org/wiki/File:Monumento_a_Isabel_Zendal.jpg", "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/18/Monumento_a_Isabel_Zendal.jpg/1920px-Monumento_a_Isabel_Zendal.jpg"},
    {"title": "Mapa de la América Española en 1800", "license": "CC BY 4.0", "artist": "Floppa Historico", "source_page": "https://commons.wikimedia.org/wiki/File:Mapa_de_la_Am%C3%A9rica_Espa%C3%B1ola_en_1800.png", "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/23/Mapa_de_la_Am%C3%A9rica_Espa%C3%B1ola_en_1800.png/1920px-Mapa_de_la_Am%C3%A9rica_Espa%C3%B1ola_en_1800.png"},
    {"title": "Ang Espedisyong Balmis historical marker", "license": "CC0", "artist": "Eugene Alvin Villar", "source_page": "https://commons.wikimedia.org/wiki/File:Ang_Espedisyong_Balmis_NHI_historical_marker.webp", "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4b/Ang_Espedisyong_Balmis_NHI_historical_marker.webp/1920px-Ang_Espedisyong_Balmis_NHI_historical_marker.webp.png"},
]
SEGMENTS = [
    "En 1803, un barco salió de A Coruña con una misión que parecía imposible: llevar una vacuna viva al otro lado del océano, sin neveras, sin aviones y sin laboratorios modernos.",
    "La viruela mataba y dejaba cicatrices en todo el mundo. Edward Jenner había demostrado una nueva forma de protección, pero el material vacunal perdía eficacia durante las largas travesías.",
    "El médico español Francisco Javier Balmis propuso una expedición financiada por Carlos cuarto. No bastaba con transportar la vacuna: también debían enseñar a conservarla y crear juntas locales de vacunación.",
    "La solución fue una cadena humana. Veintidós niños transportaron el fluido vacunal de brazo en brazo, bajo el cuidado de Isabel Zendal. Fue una hazaña sanitaria, pero también una historia que exige recordar la vulnerabilidad de esos niños.",
    "La expedición llegó a Canarias, América y Filipinas. José Salvany dirigió una ruta por Sudamérica, mientras Balmis continuó hacia México y el Pacífico. En cada escala, el conocimiento debía sobrevivir tanto como la vacuna.",
    "Su legado no es una leyenda de héroes perfectos. Es una lección sobre cooperación, logística y responsabilidad. Cuando una idea puede salvar vidas, el valor no consiste solo en imaginarla: consiste en construir la cadena humana que la hace llegar.",
]


def run(*args: str) -> None:
    subprocess.run(args, check=True)


def commons_asset(asset: dict, index: int) -> dict:
    license_name = asset["license"]
    if not any(label in license_name.casefold() for label in ("public domain", "cc0", "cc by", "cc-by")):
        raise RuntimeError(f"unsupported license for asset {index}")
    url = asset["url"]
    suffix = Path(url.split("?", 1)[0]).suffix.lower() or ".jpg"
    target = PILOT / "assets" / f"scene-{index:02d}{suffix}"
    if not target.exists() or target.stat().st_size < 10_000:
        run("curl", "-sS", "-L", "--fail", "--retry", "2", "--connect-timeout", "10", "--max-time", "45", "-A", "EuropeanWisdomPilot/1.0", "-o", str(target), url)
    return {"scene": index, "title": asset["title"], "source_page": asset["source_page"], "license": license_name, "artist": asset["artist"], "local_file": str(target.relative_to(PILOT))}


def duration(path: Path) -> float:
    result = subprocess.run(["/opt/homebrew/bin/ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)], check=True, capture_output=True, text=True)
    return float(result.stdout.strip())


def timestamp(seconds: float) -> str:
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def caption_chunks(text: str, start: float, end: float, words_per_chunk: int = 6) -> list[dict]:
    words = text.split()
    chunks = [" ".join(words[i:i + words_per_chunk]) for i in range(0, len(words), words_per_chunk)]
    total = len(words)
    cursor = start
    result = []
    for chunk in chunks:
        chunk_end = cursor + (end - start) * len(chunk.split()) / total
        result.append({"start": cursor, "end": chunk_end, "text": chunk})
        cursor = chunk_end
    return result


def main(rebuild: bool = False) -> None:
    for folder in (PILOT / "assets", PILOT / "audio", PILOT / "scenes", PILOT / "output"):
        folder.mkdir(parents=True, exist_ok=True)
    attribution = [commons_asset(title, i) for i, title in enumerate(ASSETS, 1)]
    scene_files, timeline, cursor = [], [], 0.0
    for index, (segment, asset) in enumerate(zip(SEGMENTS, attribution), 1):
        audio = PILOT / "audio" / f"scene-{index:02d}.aiff"
        if rebuild or not audio.exists() or audio.stat().st_size < 10_000:
            run("say", "-v", "Mónica", "-r", "135", "-o", str(audio), segment)
        seconds = duration(audio) + 0.25
        image = PILOT / asset["local_file"]
        scene = PILOT / "scenes" / f"scene-{index:02d}.mp4"
        zoom = "min(zoom+0.0007,1.10)" if index % 2 else "if(lte(zoom,1.0),1.10,max(1.0,zoom-0.0007))"
        if rebuild or not scene.exists() or scene.stat().st_size < 100_000:
            run("ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(image), "-i", str(audio), "-vf", f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,zoompan=z='{zoom}':d=1:s=1920x1080:fps=30,eq=brightness=-0.08:saturation=0.82,drawbox=x=0:y=0:w=iw:h=ih:color=0x000020@0.18:t=fill,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-c:a", "aac", "-b:a", "160k", "-t", f"{seconds:.3f}", str(scene))
        scene_files.append(scene)
        timeline.append({"scene_id": f"scene-{index:02d}", "start": cursor, "end": cursor + seconds, "narration": segment, "asset": asset})
        cursor += seconds
    concat = PILOT / "scenes" / "concat.txt"
    concat.write_text("".join(f"file '{path.name}'\n" for path in scene_files))
    master = PILOT / "output" / "balmis-es-master.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(master))
    srt = PILOT / "output" / "balmis-es-master.srt"
    captions = [caption for item in timeline for caption in caption_chunks(item["narration"], item["start"], item["end"], 12)]
    srt.write_text("\n\n".join(f"{i}\n{timestamp(item['start'])} --> {timestamp(item['end'])}\n{item['text']}" for i, item in enumerate(captions, 1)) + "\n")
    preview = PILOT / "output" / "balmis-es-master-captioned.mp4"
    style = "FontName=Arial,FontSize=14,PrimaryColour=&H00FFFFFF,OutlineColour=&H00101010,BackColour=&H80000000,BorderStyle=1,Outline=1,Shadow=2,MarginL=70,MarginR=70,MarginV=35,Alignment=2"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(master), "-vf", f"subtitles=filename='{srt}':force_style='{style}'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "copy", str(preview))
    (PILOT / "output" / "balmis-es-master.vtt").write_text("WEBVTT\n\n" + "\n\n".join(f"{timestamp(item['start']).replace(',', '.')} --> {timestamp(item['end']).replace(',', '.')}\n{item['text']}" for item in captions) + "\n")
    short_indices = (3, 4, 6)
    short_scene_files, short_timeline, short_cursor = [], [], 0.0
    crop_positions = {3: 0.48, 4: 0.42, 6: 0.50}
    for index in short_indices:
        source = timeline[index - 1]
        source_scene = PILOT / "scenes" / f"scene-{index:02d}.mp4"
        short_scene = PILOT / "scenes" / f"short-scene-{index:02d}.mp4"
        crop_x = crop_positions[index]
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(source_scene), "-vf", f"scale=-2:1920,crop=1080:1920:x=(in_w-out_w)*{crop_x}:y=0,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-c:a", "copy", str(short_scene))
        seconds = source["end"] - source["start"]
        short_scene_files.append(short_scene)
        short_timeline.append({"source_scene_id": source["scene_id"], "source_start": source["start"], "source_end": source["end"], "start": short_cursor, "end": short_cursor + seconds, "narration": source["narration"], "crop_x_ratio": crop_x})
        short_cursor += seconds
    short_concat = PILOT / "scenes" / "short-concat.txt"
    short_concat.write_text("".join(f"file '{path.name}'\n" for path in short_scene_files))
    short_raw = PILOT / "output" / "balmis-es-short-01.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(short_concat), "-c", "copy", str(short_raw))
    short_captions = [caption for item in short_timeline for caption in caption_chunks(item["narration"], item["start"], item["end"], 4)]
    short_srt = PILOT / "output" / "balmis-es-short-01.srt"
    short_srt.write_text("\n\n".join(f"{i}\n{timestamp(item['start'])} --> {timestamp(item['end'])}\n{item['text']}" for i, item in enumerate(short_captions, 1)) + "\n")
    short_preview = PILOT / "output" / "balmis-es-short-01-captioned.mp4"
    short_style = "FontName=Arial,FontSize=9,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00101010,BackColour=&H80000000,BorderStyle=1,Outline=1,Shadow=2,MarginL=48,MarginR=48,MarginV=50,Alignment=2"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(short_raw), "-vf", f"subtitles=filename='{short_srt}':force_style='{short_style}'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "copy", str(short_preview))
    manifest = {"title": "La expedición que llevó una vacuna viva a través del mundo", "language": "es", "topic": "Expedición Balmis", "duration_seconds": cursor, "status": "editorial_review_required", "upload": {"enabled": False, "privacy": "private", "attempted": False}, "sources": [{"title": "Ministerio de Cultura — Expedición Balmis", "url": "https://www.cultura.gob.es/en/cultura/areas/archivos/mc/centros/cida/4-difusion-cooperacion/4-1-guias-de-lectura/homenaje-personal-sanitario/expedicion-balmis.html"}, {"title": "Biblioteca Nacional de España — prensa de la época", "url": "https://www.bne.es/es/blog/blog-bne/la-expedicion-de-la-vacuna-de-balmis-en-la-prensa-de-la-epoca"}, {"title": "PubMed — first immunization campaign", "url": "https://pubmed.ncbi.nlm.nih.gov/19329842/"}], "timeline": timeline, "shorts": [{"id": "short-01", "duration_seconds": short_cursor, "source_timeline": short_timeline, "status": "visual_review_required", "upload_attempted": False}]}
    (PILOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"pilot_ready=true duration_seconds={cursor:.1f} upload_attempted=false")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true")
    main(parser.parse_args().rebuild)
