# About

This project is my Undergraduate Thesis from the Aeronautics Institute of Technology (ITA). It utilizes an algorithm based on heuristics to pack irregular polygons within the minimal amount of pages. The datasets used for this project are in the ./dataset folder.

# Setup

The requirements.txt contains all packages that you need to install to run this project. Specifically for Windows, it's a little bit tricky to install the cairosvg package (required if you want to add a new dataset). If you're running on Windows, you should:

1. Install Cairo for Windows (https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer)
2. Add folder with libcairo-2.dll (probably C:\Program Files\GTK3-Runtime Win64\bin) to PATH

# Add new datasets

1. Add your svg file with the pieces in the rawDataset folder
2. In the preprocessDataset.py script, add your dataset name in the supportedDatasets variable
3. Run the preprocessDataset.py script

# Run the algorithm

Create a ./results folder to store the results. Then run the src/main.py code. You can also use the make command for it.

You can customize the solution parameters by modifying the SolveParams object in main.py.






