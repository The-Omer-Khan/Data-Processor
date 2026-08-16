# Data-Processor v.1.0
A Tkinter based application to process large data.

This application is a recreation of a processing app I developed a while ago.
I wanted to develop it again because the core ideas were quite functional, and enhance it visually and computationally. 

## Major Features

#### Data Cleaning 
This application can be adapted to handle different kinds of duplicate or incomplete data.
The main examples are for commonly found data columns in large datasets.

#### Parallel Processing
The intention is to handle very large data files, in gigabytes. By using pandas and parallel processing the nominal 
speed of output is greatly increased.

## Upcoming Features

##### Flexible File Type Support
Valid Comma Separated (CSV) and Excel Files can both be processed on this.

##### File Split Options
Extremely large files, (think multiple GB) can be tedious to process and handle. 
This will be an extended functionality that allows files to be processed into multiple smaller files.

##### Direct Data Upload
Direct Data append and upload to a selected cloud provider will allow data to be saved once processed. 
