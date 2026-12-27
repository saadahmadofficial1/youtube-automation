# European Wisdom pipeline

European Wisdom is my YouTube channel about the history of Spain, France and Germany, in Spanish, French and German. This repository holds the part that plans each video, keeps track of it, checks it, and stops it from going online before I approve it.

The first film that went through it is [the expedition that carried a live vaccine around the world](https://www.youtube.com/watch?v=ow8wA4P97GY). It is 76 seconds long, in Spanish.

I set the rules and approve the films. AI coding agents wrote the Python.

## How a video moves through it

1. **Research.** Every claim needs a source, and every picture needs a licence.
2. **Script and scenes.** One master version, saved scene by scene, so a bad scene can be fixed without redoing the rest.
3. **Languages.** A place for the Spanish, French and German versions.
4. **Shorts.** Cut at the end of a sentence, never in the middle.
5. **Checks.** A person looks at sources, licences, sound, subtitles and repeated content.
6. **Approval.** `publish` refuses any job I haven't approved. If the details change after that, it asks again.

Each job is saved after every step. If something stops, it continues from there.

Writing the scripts, recording the voice and rendering the film happen outside this repository. The one exception is the [build script](scripts/build_balmis_pilot.py) for that first film.

## Try it

You need Python 3. This makes a test plan with sample text. It does not make a video or contact YouTube.

```bash
python3 -m src.cli new "How Roman roads shaped Europe"
python3 -m src.cli run JOB_ID --smoke
python3 -m src.cli upload JOB_ID
python3 -m unittest discover -s tests -v
```

Use the job ID that the first command prints. `upload` only writes a practice receipt. A real upload needs `approve` and then `publish`, with your own YouTube access.

## Read more

- [Editorial policy](docs/EDITORIAL_POLICY.md): what the channel will and won't publish
- [Quality and licensing](docs/QUALITY_AND_LICENSING.md): the checks in detail
- [Third-party notices](docs/THIRD_PARTY_NOTICES.md)

There is also [a smaller demo](https://github.com/saadahmadofficial1/youtube-automation-pipeline) with the account parts removed.
