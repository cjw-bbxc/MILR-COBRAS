# LR-COBRAS: A Logic Reasoning-Driven Interactive Medical Image Data Annotation Algorithm

[![standard-readme compliant](https://img.shields.io/badge/readme%20style-standard-brightgreen.svg?style=flat-square)](https://github.com/RichardLitt/standard-readme)

## Table of Contents

- [Citation](#Citation)
- [Background](#background)
- [Install](#install)
- [Datasets](#datasets)
- [Usage](#usage)
- [Contact](#contact)
- [License](#license)

## Citation

If you use MILR-COBRAS in your research, please cite our paper:

```bibtex
@article{zhou2025lrcobras,
  title     = {{LR-COBRAS:} {A} logic reasoning-driven interactive medical image data annotation algorithm},
  author    = {Zhou, Ning and Cao, Jiawei},
  journal   = {Computerized Medical Imaging and Graphics},
  volume    = {124},
  pages     = {102623},
  year      = {2025},
  doi       = {10.1016/j.compmedimag.2025.102623}
}
```

[![Paper](https://img.shields.io/badge/Paper-Elsevier-blue)](https://doi.org/10.1016/j.compmedimag.2025.102623)



## Background

The volume of image data generated in the medical field is continuously increasing. Manual annotation is both costly and prone to human error. Additionally, deep learning-based medical image algorithms rely on large, accurately annotated training datasets, which are expensive to produce and often result in instability. This study introduces LR-COBRAS, an interactive computer-aided data annotation algorithm designed for medical experts. LR-COBRAS aims to assist healthcare professionals in achieving more precise annotation outcomes through interactive processes, thereby optimizing medical image annotation tasks. The algorithm enhances must-link and cannot-link constraints during interactions through a logic reasoning module. It automatically generates potential constraint relationships, reducing the frequency of user interactions and improving clustering accuracy. By utilizing rules such as symmetry, transitivity, and consistency, LR-COBRAS effectively balances automation with clinical relevance. Experimental results based on the MedMNIST+ dataset demonstrate that LR-COBRAS significantly outperforms existing methods in clustering accuracy, efficiency, and interactive burden, showcasing superior robustness and applicability. This algorithm provides a novel solution for intelligent medical image analysis. The source code for our
implementation is available on https://github.com/cjw-bbxc/MILR-COBRAS.

## Install

To facilitate environment setup, we have provided an environment.yml file in the repository, which specifies all required dependencies for Python 3. Users can create the environment using: `conda env create -f environment.yml`.

For components requiring Prolog, we used SWI-Prolog version 8.5.20. We recommend downloading and installing this version from the official SWI-Prolog website (https://www.swi-prolog.org/) to avoid version-related issues. Detailed installation instructions are provided in the repository’s README file.

## Datasets

Main Datasets:

MedMNIST+: https://zenodo.org/records/10519652

ChestX-ray8: https://nihcc.app.box.com/v/ChestXray-NIHCC/folder/36938765345

Other Test Datasets:

Caltech 256: https://zenodo.org/records/10519652

CIFAR100: https://www.kaggle.com/datasets/melikechan/cifar100/data

ImageNet: https://www.kaggle.com/datasets/lijiyu/imagenet

## Usage

After installing and configuring all environments, please use the following command to run the program example

```shell
python cobras_ts_cli.py --visual --images ./datasets/dermatosis/1000
```

## Contact

If you have any questions, feel free to raise an issue or contact me at my email: lkx.bbxc@gmail.com.

## License

[MIT](LICENSE)

