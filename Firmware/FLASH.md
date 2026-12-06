pip install esptool

esptool --chip esp32s3 --port [YOUR_COM] erase_flash 

esptool --chip esp32s3 --port [YOUR_COM] --baud 460800 write_flash -z 0x0 "[PATH_TO_FIRMWARE.bin]"

If  these command show any error:-

python -m esptool --chip esp32s3 --port [YOUR_COM] erase_flash 

python -m esptool --chip esp32s3 --port [YOUR_COM] --baud 460800 write_flash -z 0x0 "[PATH_TO_FIRMWARE.bin]"
