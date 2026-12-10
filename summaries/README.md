# Shruti summaries

The Markdown files here are Shruti's original guides. Each section is both a narrated chapter and one page of its companion PDF. No text, publisher cover art, or recording from the original editions is bundled.

## References

- *Ikigai*, Héctor García and Francesc Miralles: [Penguin's book page](https://www.penguin.co.uk/books/434703/ikigai-by-miralles-hector-garcia-and-francesc/9781473554030).
- *7 Secrets of Shiva*, Devdutt Pattanaik: [the author's book page](https://devdutt.com/7-secrets-of-shiva/).
- *The Mom Test*, Rob Fitzpatrick: [the author's book site](https://www.momtestbook.com/).

The narration is synthetic, produced with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), using the `af_heart` voice, and is not the publishers' narration. The model is not part of the APK.

## Regenerate the bundled files

Install FFmpeg, eSpeak NG, and the Python dependencies below. Get the `kokoro-v1.0.onnx` and `voices-v1.0.bin` files from the [Kokoro ONNX v1.0 model release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0), then run from the repository root:

```bash
python -m pip install 'kokoro-onnx==0.5.0' reportlab
python scripts/generate-summaries.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin
```

The script writes the PDFs and chapter MP3s into `app/src/main/assets/books/`.
