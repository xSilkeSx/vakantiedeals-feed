# scherper-x4.onnx

Maakt kleine feedfoto's (meestal 1200x800) scherp groter voor de story en de Facebook-afbeelding
(zie `vul()` in `scripts/maak_story.py`).

Het is het Real-ESRGAN-model *realesr-general-x4v3*, half gemengd met *realesr-general-wdn-x4v3*
(ontruisen op sterkte 0,5, zoals de standaard van Real-ESRGAN), omgezet naar ONNX zodat het
met alleen `onnxruntime` draait (geen torch nodig). Een foto kost zo'n 3 tot 4 seconden op de CPU.

Bron: https://github.com/xinntao/Real-ESRGAN (BSD 3-Clause License, Copyright (c) 2021, Xintao Wang).
