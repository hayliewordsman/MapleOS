// Included by sway/tree/container.c in the maplOS build of Sway.
#include <math.h>

// Use output-local logical units. Workspace bounds also reflect exclusive
// surfaces, e.g. the on-screen keyboard. Leave single-app phones alone.
bool mapl_workarea(struct sway_container *con, struct wlr_box *box) {
	struct sway_workspace *ws = con ? con->pending.workspace : NULL;
	struct sway_output *out = ws ? ws->output : NULL;
	if (!out || out->width < 600 || out->height < 480 ||
			(out->height < 600 && out->width < 800)) {
		return false;
	}
	int top = fmax(ws->y, out->ly + 48);
	int bottom = fmin(ws->y + ws->height, out->ly + out->height - 110);
	if (bottom <= top || ws->width < 1) {
		return false;
	}
	*box = (struct wlr_box){ws->x, top, ws->width, bottom - top};
	return true;
}

// Bound every floating toplevel, including transient and fixed-size clients.
// The shell canvas itself is tiled. No app-specific list or title matching.
void mapl_constrain(struct sway_container *con) {
	struct wlr_box box;
	if (!con->view || !container_is_floating(con) || !mapl_workarea(con, &box)) {
		return;
	}
	struct sway_container_state *p = &con->pending;
	double x = p->x, y = p->y, w = p->width, h = p->height;
	if (con->mapl_zoom) {
		p->x = box.x;
		p->y = box.y;
		p->width = box.width;
		p->height = box.height;
	} else {
		p->width = fmin(w, box.width);
		p->height = fmin(h, box.height);
		p->x = fmax(box.x, fmin(x, box.x + box.width - p->width));
		p->y = fmax(box.y, fmin(y, box.y + box.height - p->height));
	}
	if (p->x != x || p->y != y || p->width != w || p->height != h) {
		view_autoconfigure(con->view);
	}
}

// Keep the tiled desktop visible even for clients requesting fullscreen.
// Acknowledge client state separately so its restore button still works.
bool mapl_zoom(struct sway_container *con, bool enable) {
	struct wlr_box box;
	if (!con || !con->view || !container_is_floating(con) ||
			!mapl_workarea(con, &box)) {
		return false;
	}
	if (enable != con->mapl_zoom) {
		struct sway_container_state *p = &con->pending;
		if (enable) {
			con->mapl_restore = (struct wlr_box){p->x, p->y, p->width, p->height};
		} else {
			p->x = con->mapl_restore.x;
			p->y = con->mapl_restore.y;
			p->width = con->mapl_restore.width;
			p->height = con->mapl_restore.height;
			view_autoconfigure(con->view);
		}
		con->mapl_zoom = enable;
		node_set_dirty(&con->node);
	}
	return true;
}
