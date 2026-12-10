Last update: 03/12/2026
Database modification implementing improves for determining points in the curve and adding new columns.

MODIFICATIONS ON THE PREVIOUS VERSION
3 new columns were added in "Category II". "Cross section", "Horizontal reinforcement" and "Horizontal reinforcement amount" are described in the "Fields" csv.
2 new columns were added in "Category V". "Vdriftcr+" and "Vdriftcr-" are described in the "Fields" csv.
Envelope curves and bilinear curves were corrected in some cases (csv files in folders "03_envelope_Pavia", "04_envelope_EPFL", "05_bilinear_curve_Pavia", "06_bilinear_curve_EPFL"). Those respective values in "Category VI" and "Category VII" were updated in the database
Values of "Category V" were updated for the specimens 118-123 and 227-236.
1 new test (N_id 237) was included to the database. The 9 other new tests of the delivery (N_id 238 to 246) are not in this copy: they come through the contribution form. With the new test, also F-d curves and figures were included in the respective folders (from folder "02_" to "10_").
References and Fig_references were updated.

GENERAL DESCRIPTION
Database of 237 shear and compression tests on modern masonry walls reported in the literature.
The information contained in this database is primarily (188 tests) taken from:
Morandi et al., 2018:  P. Morandi, L. Albanesi, F. Graziotti, T. Li Piani, A. Penna, G. Magenes, Development of a dataset on the in-plane experimental response of URM piers with bricks and blocks, Construction and Building Materials 190 (2018) 593–611. doi:10.1016/j.conbuildmat.2018.09.070
Morandi& Albanesi, 2026: P. Morandi, L. Albanesi, Experiment-based definition of limit states and derivation of in-plane drift capacity of brick and block urm walls for seismic design and assessment, Bulletin of Earthquake Engineering 24 (3) (2026) 1635–1683. doi:10.1007/s10518-025-02313-8 and further complemented.
Retrieved from https://drive.google.com/open?id=14hnlBUtTTzvtagF9VysYCtxTkq0W-A-u
This dataset has been updated by the authors (01/10/2026) by including 37 new tests (reaching a total number of 226 tests) but it is still not published.
11 additional tests were included from an experimental campaign conducted in EPFL.
The database contains mainly unreinforced masonry specimens of rectangular cross section. However, 1 specimen includes bed joint reinforcement (BJR). 

DATABASE CONTENT
The database is contained in "ModernMasonryDatabase_EIA.xlsx" (Database tab) and "ModernMasonryDatabase_EIA_Database.csv".
The table includes 76 columns (#1, #2, ...) organised in 8 categories (I, II, ...).

[I] General Information (5 columns)
#01 N_id: number assigned to the test/specimen. This number is used for naming the curves files and figures. N_id remains unchanged independent of new tests additions or removals, because it is the notation to name the additional files (data and figures). (n decimals: NA)
#02 Reference: literature reference of the campaign. (n decimals: NA)
#03 Institution: institution that conducted the test. (n decimals: NA)
#04 Year: year of the document containing the test. (n decimals: NA)
#05 Specimen name: name of the specimen in the original reference. (n decimals: NA)
[II] Wall Characteristics (8 columns)
#06 Unit type: HC (Hollow Clay), AAC (Autoclaved Aerated Concrete), CS (Calcium Silicate), LAC (Lightweight Aggregate Concrete), SB-C (Solid Brick Clay), SB-CS (Solid Brick Calcium Silicate), CB (Concrete Brick), HCB (Hollow Concrete Block). (n decimals: NA)
#07 N° Courses: number of unit courses. (n decimals: NA)
#08 H [mm]: height of the specimen. (n decimals: 3)
#09 L [mm]: length of the specimen. (n decimals: 3)
#10 t [mm]: length of the specimen. (n decimals: 3)
#11 Bed joints: GP (General Purpose), TL (Thin Layer). (n decimals: NA)
#12 Head joints: F (Filled), TF (Thin Filled), MP (Mortar Pocket), UTG (Unfilled, Tongue and Groove), U (Unfilled). (n decimals: NA)
#13 H/L [-]: aspect ratio.(n decimals: 2)
#14 Cross section [-]: Geometry of the specimen cross section: Rectangular, I-shape, T-shapre, C-shape, L-shape, Other.(n decimals: NA)
#15 Horizontal reinforcement [-]: Type of horizontal reinforcement included, if any (e.g., BJR truss-type, BJR mesh, BJR single bars, etc.).(n decimals: NA)
#16 Horizontal reinforcement amount [%]: Quantity of horizontal reinforcement included in the specimen in terms of the reinforcement ratio rhoh (ratio of reinforcement cross-sectional area to specimen lateral area).(n decimals: 3)
[III] Material Properties (19 columns)
#17 Void ratio (min) [%]: percentage of voids reported. Minimum value of the range. (n decimals: 0, rounded to the unit)
#18 Void ratio (max) [%]: percentage of voids reported. Maximum value of the range. (n decimals: 0, rounded to the unit)
#19 Unit density [kg/m3]: gross density of units (weight over the gross volume of the units). (n decimals: 0, rounded to the unit)
#20 lb [mm]: average length of the unit. (n decimals: 0, rounded to the unit)
#21 wb [mm]: average width of the unit. (n decimals: 0, rounded to the unit)
#22 hb [mm]: average height of the unit. (n decimals: 0, rounded to the unit)
#23 fb,perp [MPa]: mean compressive strength of units in the direction perpendicular to the bed joint. (n decimals: 2)
#24 fb,norm,perp [MPa]: normalised compressive strength of units in the direction perpendicular to the bed joint. (n decimals: 2)
#25 fb,paral [MPa]: mean compressive strength of units in the direction parallel to the bed joint. (n decimals: 2)
#26 fb,norm,paral [MPa]: normalised compressive strength of units in the direction parallel to the bed joint. (n decimals: 2)
#27 Strength class: mortar strength class reported in the test campaign. (n decimals: NA)
#28 fmo [MPa]: mean compressive strength of mortar. When this parameter was not reported, the minimum value according to the strength class was considered. (n decimals: 2)
#29 fm,c [MPa]: mean compressive strength of masonry. (n decimals: 2)
#30 fm,t [MPa]: mean diagonal tensile strength of masonry. (n decimals: 2)
#31 Emo [MPa]: elastic modulus of mortar. (n decimals: 0, rounded to the unit)
#32 Em [MPa]: elastic modulus of masonry. (n decimals: 0, rounded to the unit)
#33 Gm [MPa]: shear modulus of masonry. (n decimals: 0, rounded to the unit)
#34 fv0 [MPa]: initial shear strength of masonry. (n decimals: 2)
#35 μ [-]: friction coefficient of masonry. (n decimals: 2)
[IV] Test setup (4 columns)
#36 Boundary conditions: test boundary conditions reported in the test campaign: DF (Double fixed), C (Cantilever), O (Other). (n decimals: NA)
#37 H0/H [-]: shear span ratio (height of zero moment-to-wall height ratio). When this value has not been provided, we have considered that "Cantilever" correspond to 1.0 and "Double fixed" to 0.5. (n decimals: 2)
#38 σ0 [MPa]: compressive axial stress (total axial load divided by gross cross section of the specimen). (n decimals: 2)
#39 ALR [-]: axial load ratio (compressive axial stress divided by the mean compressive strength of the masonry). (n decimals: 2)
[V] Force-displacement response (14 columns)
#40 F-d data: availability of displacement vs force curve as data files. (n decimals: NA)
#41 F-d figure: availability of displacement vs force curve only as a figure from where it can be manually traced envelopes and bilinear curves. (n decimals: 2)
#42 Env curve: availability of envelope curve as data files. If either F-d data or F-d figure is "Yes", then the envelope can be obtained. (n decimals: 2)
#43 Bil curve: availability of bilinear idealisation curve as data files. If either F-d data or F-d figure is "Yes", then the bilinear idealisation can be obtained. (n decimals: 2)
#44 Failure mode: S (Shear), F (Flexure), H- (Hybrid followed by two main mechanisms), G (gaping), SL (Sliding), D (uncertain). (n decimals: 2)
#45 δcr [%]: drift at onset of cracking (drift at first crack reported in the test). (n decimals: 2)
#46 Vδcr+ [kN]: shear force on the envelope curve at the onset of cracking in the positive direction. (n decimals: 0, rounded to the unit)
#47 Vδcr- [kN]: shear force on the envelope curve at the onset of cracking in the negative direction. (n decimals: 0, rounded to the unit)
#48 δVmax+ [%]: drift at maximum shear force in the positive direction. (n decimals: 2)
#49 δVmax- [%]: drift at maximum shear force in the negative direction. (n decimals: 2)
#50 Vmax+ [kN]: maximum shear force in the positive direction. (n decimals: 0, rounded to the unit)
#51 Vmax- [kN]: maximum shear force in the negative direction. (n decimals: 0, rounded to the unit)
#52 δmax+ [%]: maximum drift recorded under controlled conditions (before collapse) in the positive direction. (n decimals: 2)
#53 δmax- [%]: maximum drift recorded under controlled conditions (before collapse) in the negative direction. (n decimals: 2)
#54 Vδmax+ [kN]: shear force at maximum drift recorded under controlled conditions (before collapse) in the positive direction. (n decimals: 0, rounded to the unit)
#55 Vδmax- [kN]: shear force at maximum drift recorded under controlled conditions (before collapse) in the negative direction. (n decimals: 0, rounded to the unit)
[VI] Bilinear idealisation Pavia (10 columns)
#56 Vbil+ [kN]: equivalent shear force of the bilinear curve's plateau in the positive direction. This corresponds to the mean value of each shear force of the cyclic bilinear curve's plateau in the positive direction. The shear force of the cyclic bilinear curve's plateau in the positive direction (horizontal branch), determined by ensuring that the areas below the positive cyclic envelope curve and below the equivalent bilinear curve are equal. (n decimals: 0, rounded to the unit)
#57 Vbil- [kN]: equivalent shear force of the bilinear curve's plateau in the negative direction. This corresponds to the mean value of each shear force of the cyclic bilinear curve's plateau in the negative direction. The shear force of the cyclic bilinear curve's plateau in the negative direction (horizontal branch), determined by ensuring that the areas below the negative cyclic envelope curve and below the equivalent bilinear curve are equal. (n decimals: 0, rounded to the unit)
#58 δy+ [%]: equivalent yielding drift in th positive direction. This corresponds to the mean value of each cyclic yielding drift in the positive direction. The  cyclic yielding drift in the positive direction is determined by intersecting the two branches of the positive cyclic envelope. (n decimals: 2)
#59 δy- [%]: equivalent yielding drift in th negative direction. This corresponds to the mean value of each cyclic yielding drift in the negative direction. The  cyclic yielding drift in the negative direction is determined by intersecting the two branches of the negative cyclic envelope. (n decimals: 2)
#60 δu+ [%]: equivalent ultimate drift in the positive direction. This corresponds to the minimum value of each cyclic ultimate drift in the positive direction. The cyclic ultimate drift in the positive direction is the drift obtained  at 20% drop of positive maximum shear force in the positive cyclic envelope. (n decimals: 2)
#61 δu- [%]: equivalent ultimate drift in the negative direction. This corresponds to the minimum value of each cyclic ultimate drift in the negative direction. The cyclic ultimate drift in the negative direction is the drift obtained  at 20% drop of negative maximum shear force in the negative cyclic envelope. (n decimals: 2)
#62 keff+ [kN/mm]: equivalent effective stiffness in the positive direction. This corresponds to the ratio between the equivalent shear force of the bilinear curve's plateau and the equivalent yield drift in the positive direction. (n decimals: 1)
#63 keff- [kN/mm]: equivalent effective stiffness in the negative direction. This corresponds to the ratio between the equivalent shear force of the bilinear curve's plateau and the equivalent yield drift in the negative direction. (n decimals: 1)
#64 μu+ [-]: ductility (equivalent ultimate drift-to-equivalent yielding drift ratio) in the positive direction. (n decimals: 2)
#65 μu- [-]: ductility (equivalent ultimate drift-to-equivalent yielding drift ratio) in the negative direction. (n decimals: 2)
[VII] Bilinear idealisation EPFL (10 columns)
#66 Vbil+ [kN]: shear force of the bilinear curve's plateau in the positive direction (horizontal branch), determined by ensuring that the areas below the positive envelope curve and below the equivalent bilinear curve are equal. (n decimals: 0, rounded to the unit)
#67 Vbil- [kN]: shear force of the bilinear curve's plateau in the negative direction (horizontal branch), determined by ensuring that the areas below the negative envelope curve and below the equivalent bilinear curve are equal. (n decimals: 0, rounded to the unit)
#68 δy+ [%]: yielding drift in the positive direction, determined by intersecting the two branches of the positive envelope. (n decimals: 2)
#69 δy- [%]: yielding drift in the negative direction, determined by intersecting the two branches of the negative envelope. (n decimals: 2)
#70 δu+ [%]: ultimate drift in the positive direction, equivalent to the drift where the positive envelope undergoes 20% drop of positive maximum shear force. (n decimals: 2)
#71 δu- [%]: ultimate drift in the nagetive direction, equivalent to the drift where the negative envelope undergoes 20% drop of negative maximum shear force. (n decimals: 2)
#72 keff+ [kN/mm]: effective stiffness in the positive direction (secant to positive envelope at 70% of the positive maximum shear force). This slope determine the inclined branch of the positive envelope. (n decimals: 1)
#73 keff- [kN/mm]: effective stiffness in the negative direction (secant to negative envelope at 70% of the negative maximum shear force). This slope determine the inclined branch of the negative envelope. (n decimals: 1)
#74 μu+ [-]: ductility (ultimate drift-to-yielding drift ratio) in the positive direction. (n decimals: 2)
#75 μu- [-]: ductility (ultimate drift-to-yielding drift ratio) in the negative direction. (n decimals: 2)
[VII] Cracks (1 column)
#76 Crack measurements: crack measurements reported, specifying the method used: No (if no crack measurements were conducted), method implemented/short description (DIC, deep learning, fractal, etc). (n decimals: NA)

FOLDER ORGANISATION OF THE COMPLETE DATA (INCLUDING CURVES AND IMAGES)
The folder "01_references" contains the details of the references where the data of each test specimen is contained and from where the figures were extracted. The information is stored in the csv files "ModernMasonryDatabase_EIA_References.csv" (for the data) and "ModernMasonryDatabase_EIA_Fig_references.csv" (for the figures), indicating the "Reference ID", "Institution ID" and "Year" that are referred in the "Reference", "Institution" and "Year" columns of "ModernMasonryDatabase_EIA_Database.csv". In addition to the csv files, there is 1 bib file containing all the references in bibtex format "ModernMasonryDatabase_EIA_References.bib".
The folder "02_fd_curve" contains the force-displacement curves in terms of drift [%] and force [kN] stored in csv files, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "fd_curve_N"
The folder "03_envelope_Pavia" contains the backbone cyclic envelopes in the positive and negative direction in terms of drift [%] and force [kN] stored in csv files, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "envelope_N_pos_cycleM" or "envelope_N_neg_cycleM" (where M is the number of cycle according to the loading protocol, normally taking values 2 or 3). In addition it contains the global envelope curves in the positive and negative directions following the format "envelope_N_pos" and "envelope_N_neg"
The folder "04_envelope_EPFL" contains the backbone envelopes in the positive and negative direction in terms of drift [%] and force [kN] stored in csv files, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "envelope_N_pos" or "envelope_N_neg"
The folder "05_bilinear_curve_Pavia" contains the cyclic bilinear idealisations in the positive and negative direction in terms of drift [%] and force [kN] stored in csv files, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "bilinear_N_pos_cycleM" or "bilinear_N_neg_cycleM" (where M is the number of cycle according to the loading protocol, normally taking values 2 or 3). In addition it contains the equivalent bilinear curves in the positive and negative directions obtained from the cyclic bilinear curves following the format "bilinear_N_pos" and "bilinear_N_neg"
The folder "06_bilinear_curve_EPFL" contains the bilinear idealisations in the positive and negative direction in terms of drift [%] and force [kN] stored in csv files, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "bilinear_N_pos" or "bilinear_N_neg"
The folder "07_fig_setup" contains the figures showing the test setup, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "fig_setup_N"
The folder "08_fig_failmode" contains the figures showing the failure mode of the specimen tested, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "fig_failmode_N"
The folder "09_fig_materials" contains the figures showing the material (units, mortar or assembly) of the test specimen, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "fig_mat_N"
The folder "10_fig_cracks" contains the figures showing the results of crack measurements performed on test specimens, identified according to the N column in "ModernMasonryDatabase_EIA_Database.csv" that specifies the specimen number and following the format "fig_cracks_N"
