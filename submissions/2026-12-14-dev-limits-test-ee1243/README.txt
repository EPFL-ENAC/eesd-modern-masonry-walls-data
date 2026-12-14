Modern Masonry Database: data contribution

ModernMasonryDatabase_EIA_Database.csv: the database's 4 header rows (column number, category, number in the category, name), then one row per specimen, 76 columns. N_id is blank: the curator assigns it. Categories VI (Pavia) and VII (EPFL) hold the same variables for the two bilinear idealisations: the category row tells them apart.

01_references/ModernMasonryDatabase_EIA_References.csv (optional): the header of the database's References file, then one row per new reference, with its citation if you have it. Leave Nref blank. Reference IDs that the database already has do not go here.

Response files are named after the specimen and placed in the folder of their type:
  02_fd_curve/fd_curve_<specimen>.csv
  03_envelope_Pavia/ and 04_envelope_EPFL/envelope_<specimen>_pos.csv and _neg.csv
  05_bilinear_curve_Pavia/ and 06_bilinear_curve_EPFL/bilinear_<specimen>_pos.csv and _neg.csv
  Pavia also has one file per loading cycle M: envelope_<specimen>_pos_cycleM.csv, bilinear_<specimen>_neg_cycleM.csv
  Photos, one per folder and specimen:
  07_fig_setup/fig_setup_<specimen>.jpg, 08_fig_failmode/fig_failmode_<specimen>.jpg
  09_fig_materials/fig_mat_<specimen>.jpg, 10_fig_cracks/fig_cracks_<specimen>.jpg

Curves have two columns: drift [%], horizontal_force [kN].
