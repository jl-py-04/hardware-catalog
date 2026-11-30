"""Convert catalogue database rows into response dictionaries."""


def row_to_cpu(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "socket": row[6],
        "cores": row[7],
        "threads": row[8]
    }


def row_to_gpu(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "vram_gb": row[6],
        "power_watts": row[7]
    }


def row_to_motherboard(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "socket": row[6],
        "chipset": row[7],
        "form_factor": row[8],
        "memory_type": row[9],
        "memory_slots": row[10],
        "max_memory_gb": row[11]
    }


def row_to_ram(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "memory_type": row[6],
        "capacity_gb": row[7],
        "speed_mts": row[8],
        "modules": row[9]
    }


def row_to_storage(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "storage_type": row[6],
        "capacity_gb": row[7],
        "interface": row[8],
        "form_factor": row[9],
        "read_speed_mbps": row[10],
        "write_speed_mbps": row[11]
    }


def row_to_power_supply(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "wattage": row[6],
        "form_factor": row[7],
        "efficiency_rating": row[8],
        "modularity": row[9]
    }


def row_to_case(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "case_type": row[6],
        "motherboard_form_factors": row[7],
        "psu_form_factors": row[8],
        "max_gpu_length_mm": row[9],
        "max_cpu_cooler_height_mm": row[10]
    }


def row_to_cpu_cooler(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "cooler_type": row[6],
        "supported_sockets": row[7],
        "height_mm": row[8],
        "radiator_size_mm": row[9]
    }


def row_to_case_fan(row):
    return {
        "id": row[0],
        "category": row[1],
        "manufacturer": row[2],
        "model": row[3],
        "price": row[4],
        "stock": row[5],
        "size_mm": row[6],
        "max_rpm": row[7],
        "pwm": row[8]
    }