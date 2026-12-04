Modern Masonry Database — submission starter kit

ModernMasonryDatabase_EIA_Database.csv: the database's 4 header rows (column number, category, number in the category, name), then one row per specimen, 72 columns. Leave N blank: the curator assigns it. The row for SW0.1 is an example; replace it. Categories VI (Pavia) and VII (EPFL) hold the same variables for the two bilinear idealisations: the category row tells them apart.

Response files are named after the specimen and placed in the folder of their type:
  02_fd_curve/fd_curve_<specimen>.csv
  03_envelope_Pavia/ and 04_envelope_EPFL/envelope_<specimen>_pos.csv and _neg.csv
  05_bilinear_curve_Pavia/ and 06_bilinear_curve_EPFL/bilinear_<specimen>_pos.csv and _neg.csv
  Pavia also has one file per loading cycle M: envelope_<specimen>_pos_cycleM.csv, bilinear_<specimen>_neg_cycleM.csv…
  07_fig_setup/ … 10_fig_cracks/fig_<kind>_<specimen>.jpg (the upload does not take photos yet: the curator asks for them during the review)

Curves have two columns: drift [%], horizontal_force [kN].
The column definitions are in the data dictionary on the Documentation page.