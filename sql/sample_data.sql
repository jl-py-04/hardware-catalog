-- Fictional catalogue examples for a newly created development database.
-- Prices and specifications are illustrative, not product recommendations.
-- Requires schema.sql. No user accounts, passwords or keys are included.

BEGIN;

SET LOCAL search_path = public, pg_catalog;

LOCK TABLE public.cpus, public.gpus, public.motherboards, public.ram,
    public.storage, public.power_supplies, public.cases, public.cpu_coolers,
    public.case_fans IN SHARE ROW EXCLUSIVE MODE;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.cpus
        UNION ALL SELECT 1 FROM public.gpus
        UNION ALL SELECT 1 FROM public.motherboards
        UNION ALL SELECT 1 FROM public.ram
        UNION ALL SELECT 1 FROM public.storage
        UNION ALL SELECT 1 FROM public.power_supplies
        UNION ALL SELECT 1 FROM public.cases
        UNION ALL SELECT 1 FROM public.cpu_coolers
        UNION ALL SELECT 1 FROM public.case_fans
    ) THEN
        RAISE EXCEPTION 'Sample data requires empty catalogue tables.';
    END IF;
END;
$$;

INSERT INTO public.cpus
    (category, manufacturer, model, price, stock, socket, cores, threads)
VALUES
    ('CPU', 'Example Hardware', 'Demo CPU Alpha', 129.90, 5, 'AM5', 6, 12),
    ('CPU', 'Example Hardware', 'Demo CPU Beta', 189.90, 0, 'LGA1700', 8, 16);

INSERT INTO public.gpus
    (category, manufacturer, model, price, stock, vram_gb, power_watts)
VALUES
    ('GPU', 'Example Hardware', 'Demo GPU Alpha', 249.90, 4, 8, 150),
    ('GPU', 'Example Hardware', 'Demo GPU Beta', 349.90, 2, 12, 200);

INSERT INTO public.motherboards
    (category, manufacturer, model, price, stock, socket, chipset, form_factor,
     memory_type, memory_slots, max_memory_gb)
VALUES
    ('Motherboard', 'Example Hardware', 'Demo Board Alpha', 119.90, 3,
     'AM5', 'Demo A', 'ATX', 'DDR5', 4, 128),
    ('Motherboard', 'Example Hardware', 'Demo Board Beta', 89.90, 2,
     'LGA1700', 'Demo B', 'Micro-ATX', 'DDR4', 2, 64);

INSERT INTO public.ram
    (category, manufacturer, model, price, stock, memory_type, capacity_gb,
     speed_mts, modules)
VALUES
    ('RAM', 'Example Hardware', 'Demo Memory Alpha', 79.90, 6, 'DDR5', 32, 6000, 2),
    ('RAM', 'Example Hardware', 'Demo Memory Beta', 39.90, 8, 'DDR4', 16, 3200, 2);

INSERT INTO public.storage
    (category, manufacturer, model, price, stock, storage_type, capacity_gb,
     interface, form_factor, read_speed_mbps, write_speed_mbps)
VALUES
    ('Storage', 'Example Hardware', 'Demo SSD', 69.90, 5, 'SSD', 1000,
     'NVMe', 'M.2', 7000, 5000),
    ('Storage', 'Example Hardware', 'Demo HDD', 49.90, 3, 'HDD', 2000,
     'SATA', '3.5 inch', NULL, NULL);

INSERT INTO public.power_supplies
    (category, manufacturer, model, price, stock, wattage, form_factor,
     efficiency_rating, modularity)
VALUES
    ('Power supply', 'Example Hardware', 'Demo PSU Alpha', 89.90, 4,
     650, 'ATX', NULL, 'fully modular'),
    ('Power supply', 'Example Hardware', 'Demo PSU Beta', 69.90, 2,
     550, 'SFX', NULL, 'semi-modular');

INSERT INTO public.cases
    (category, manufacturer, model, price, stock, case_type,
     motherboard_form_factors, psu_form_factors,
     max_gpu_length_mm, max_cpu_cooler_height_mm)
VALUES
    ('Case', 'Example Hardware', 'Demo Tower', 79.90, 3, 'Mid tower',
     ARRAY['ATX', 'Micro-ATX'], ARRAY['ATX'], 330, 165),
    ('Case', 'Example Hardware', 'Demo Compact', 59.90, 0, 'Mini tower',
     ARRAY['Mini-ITX'], ARRAY['SFX'], 250, 140);

INSERT INTO public.cpu_coolers
    (category, manufacturer, model, price, stock, cooler_type, supported_sockets,
     height_mm, radiator_size_mm)
VALUES
    ('CPU cooler', 'Example Hardware', 'Demo Air Cooler', 29.90, 5,
     'Air', ARRAY['AM5', 'LGA1700'], 155, NULL),
    ('CPU cooler', 'Example Hardware', 'Demo Liquid Cooler', 89.90, 2,
     'AIO', ARRAY['AM5', 'LGA1700'], NULL, 240);

INSERT INTO public.case_fans
    (category, manufacturer, model, price, stock, size_mm, max_rpm, pwm)
VALUES
    ('Case fan', 'Example Hardware', 'Demo Fan Alpha', 12.90, 10, 120, 1800, TRUE),
    ('Case fan', 'Example Hardware', 'Demo Fan Beta', 9.90, 8, 140, 1200, FALSE);

COMMIT;