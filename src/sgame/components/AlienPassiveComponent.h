#ifndef ALIEN_PASSIVE_COMPONENT_H_
#define ALIEN_PASSIVE_COMPONENT_H_

#include "../backend/CBSEBackend.h"
#include "../backend/CBSEComponents.h"

class AlienPassiveComponent : public AlienPassiveComponentBase {
public:
	AlienPassiveComponent(Entity& entity, AlienBuildableComponent& r_AlienBuildableComponent);
};

#endif // ALIEN_PASSIVE_COMPONENT_H_
